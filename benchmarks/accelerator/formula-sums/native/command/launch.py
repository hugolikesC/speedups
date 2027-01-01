"""Measure one complete new request, then replay its checks without retiming."""
from argparse import ArgumentParser
import ast
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import run,Popen,PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[4]
sys.path[:0]=[str(BASE),str(ROOT)]
from planning import NAMES,load,SEEDS,FAMILIES
from expressions import canonical
from speedups.formula import sum_formula

BINARY=("speedups-packet","expert","memory")
METHODS=("loop","python","specialist","packet","compiled")
SIZES=("small","medium","large")
BLOCKS=3
PYINTRO="""import json,sys
sys.path[:0]=sys.argv[1:3]
with open(sys.argv[3],"rb") as file:
    name,text,p=json.load(file)
"""
PROGRAMS={
    "python":PYINTRO+"from speedups.formula import sum_formula\nprint(sum_formula(text,p))",
    "loop":PYINTRO+"from ordinary import direct\nprint(direct(p))",
    "specialist":PYINTRO+"from specialist import total\nprint(total(p))",
}


def setup(temp,programs):
    cache=temp/"python"
    cache.mkdir()
    commands={}
    path=temp/"request.jsonl"
    for key in NAMES:
        folder=temp/key
        folder.mkdir()
        # Exclude the generator and its imports from the ordinary program.
        app,expert=load(key)
        source=(BASE/"examples"/key/"workload.py").read_text()
        node,=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="direct"]
        (folder/"ordinary.py").write_text(ast.get_source_segment(source,node)+"\n")
        copyfile(BASE/"specialists"/key/"specialist.py",folder/"specialist.py")
        text,p=app["generate"](1879,55,26)
        want=(str(expert(p))+"\n").encode("ascii")
        path.write_bytes(canonical(["formula",text,p])+b"\n")
        for name,body in PROGRAMS.items():
            cmd=[sys.executable,"-IS","-bb","-X","pycache_prefix="+str(cache),"-c",body,str(folder),str(ROOT),str(path)]
            result=run(cmd,stdout=PIPE,stderr=PIPE)
            assert result.returncode==0 and result.stdout==want and not result.stderr,(key,name,result)
            cmd[1]="-IBS"
            commands[key,name]=cmd
        commands[key,"packet"]=[programs["speedups-packet"],path]
        commands[key,"compiled"]=[programs["expert"],key,path]
    assert len(list(cache.rglob("ordinary.*.pyc")))==len(list(cache.rglob("specialist.*.pyc")))==24
    return path,commands


def tasks(turn):
    for i,key in enumerate(NAMES):
        app,expert=load(key)
        stamp=sha256((BASE/"examples"/key/"workload.py").read_bytes()+b"\0"+
                     (BASE/"specialists"/key/"specialist.py").read_bytes()).hexdigest()
        sizes=((8,480),(200000,480),(1000000,1200)) if i<18 else ((3,4),(640,480),(1600,1200))
        for size,(n,h) in zip(SIZES,sizes):
            seed=SEEDS[turn-1]+i
            text,p=app["generate"](seed,n,h)
            raw=canonical(["formula",text,p])+b"\n"
            value=sum_formula(text,p)
            assert type(value) is int and value==expert(p)
            tag=[FAMILIES[i//6],key,size,n,h,seed,stamp,sha256(raw).hexdigest(),str(value)]
            yield tag,text,p,value,raw,app["direct"],expert


def schedule(turn):
    jobs=list(tasks(turn))
    rng=Random(4189313)
    for mode in ("launch","call"):
        bag=[]
        for tag,*data in jobs:
            order=[]
            for _ in range(BLOCKS):
                block=list(METHODS)
                rng.shuffle(block)
                order.extend(block)
            bag.append(([mode,*tag],order if turn==1 else order[::-1],*data))
        rng.shuffle(bag)
        yield from bag if turn==1 else bag[::-1]


def record(binary,turn,dest):
    paths={name:(binary/name).resolve() for name in BINARY}
    signatures={key:sha256(p.read_bytes()).hexdigest() for key,p in paths.items()}
    meta=dict(turn=turn,blocks=BLOCKS,methods=METHODS,binaries=signatures,
              python=platform.python_version(),os=platform.system(),cpu=platform.machine())
    with TemporaryDirectory() as folder,Popen([paths["memory"]],stdin=PIPE,stdout=PIPE) as worker:
        path,cmds=setup(Path(folder),paths)
        with dest.open("xb") as log:
            log.write(canonical(meta)+b"\n")
            for i,(tag,order,text,p,value,raw,loop,special) in enumerate(schedule(turn)):
                mode,_,key=tag[:3]
                expected=f"{value}\n".encode("ascii")
                path.write_bytes(raw)
                times=[]
                for method in order:
                    if mode=="launch":
                        cmd=cmds[key,method]
                        start=perf_counter_ns()
                        proc=run(cmd,stdout=PIPE,stderr=PIPE)
                        elapsed=perf_counter_ns()-start
                        assert proc.returncode==0 and not proc.stderr and proc.stdout==expected,(tag,method,proc)
                    elif method in ("packet","compiled"):
                        data=dict(Method=method,Name=key,Source=text,Params=p)
                        worker.stdin.write(canonical(data)+b"\n")
                        worker.stdin.flush()
                        elapsed,got=map(int,worker.stdout.readline().split())
                        assert got==value,(tag,method,got)
                    else:
                        values=p.copy()
                        if method=="loop":
                            start=perf_counter_ns()
                            got=loop(values)
                        elif method=="specialist":
                            start=perf_counter_ns()
                            got=special(values)
                        else:
                            start=perf_counter_ns()
                            got=sum_formula(text,values)
                        elapsed=perf_counter_ns()-start
                        assert values==p and type(got) is int and got==value,(tag,method,got)
                    times.append(elapsed)
                log.write(canonical([tag,times])+b"\n")
                log.flush()
                if (i+1)%24==0:
                    print(mode,turn,meta["python"],"checked",(i+1)*15,"observations",flush=True)
        worker.stdin.close()
        assert worker.wait(timeout=15)==0


def replay(version,turn):
    rows=(HERE/"measurements"/f"packet-{version}-{turn}.jsonl").read_bytes().splitlines()
    meta=json.loads(rows[0])
    assert set(meta["binaries"])==set(BINARY)
    assert all(len(bytes.fromhex(x))==32 for x in meta["binaries"].values())
    assert meta["turn"]==turn and meta["blocks"]==BLOCKS and meta["methods"]==list(METHODS)
    assert meta["os"]=="Darwin" and meta["cpu"]=="arm64" and meta["python"].startswith(f"3.{version[1:]}.")
    data={}
    for line,(tag,order,*_) in zip(rows[1:],schedule(turn),strict=True):
        actual,times=json.loads(line)
        assert actual==tag and len(times)==len(order)
        assert all(type(t) is int and t>=0 for t in times)
        mode,kind,key,size=tag[:4]
        cells={m:median(t for k,t in zip(order,times) if k==m) for m in METHODS}
        assert all(v>0 for v in cells.values()) and (mode,key,size) not in data
        data[mode,key,size]=dict(kind=kind,key=key,**cells)
    assert len(data)==144
    return meta,data


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binaries",type=Path)
    p.add_argument("--turn",required=True,type=int,choices=(1,2))
    p.add_argument("--dest",required=True,type=Path)
    args=p.parse_args()
    args.dest.mkdir(exist_ok=True,parents=True)
    v=f"{sys.version_info.major}{sys.version_info.minor}"
    record(args.binaries,args.turn,args.dest/f"packet-{v}-{args.turn}.jsonl")
