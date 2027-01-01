"""Time first-call analysis on separate tuning and further examples."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE)]
from check_new import FAMILIES,NAMES,load,accelerate,loop_method
from initial.loops import accelerate as initial,loop_method as initial_method
from time_call import SIZES,LENGTHS,GRIDS,BLOCKS,MODES,FILES,PROGRAMS

GROUPS=("transfer","further")
SEEDS=(8320759,670813)
METHODS=("original","first","wrapped","initial")


def problems():
    for group,seed in zip(GROUPS,SEEDS,strict=True):
        for i,(key,kind) in enumerate(zip(NAMES,FAMILIES[group],strict=True)):
            app=load(group,key)
            fn=app["total"]
            fast=accelerate(fn)
            for j,size in enumerate(SIZES):
                if group=="transfer" and size=="small":
                    continue
                n,h=GRIDS[j] if kind=="grid" else (LENGTHS[j],480)
                args=app["generate"](seed+i,n,h)
                assert args==app["generate"](seed+i,n,h)
                assert type(args) is tuple and all(type(v) is int for v in args)
                raw=json.dumps(args,separators=(",",":")).encode("ascii")
                label=loop_method(fast,*args)
                previous=initial_method(fn,*args) if group=="transfer" else None
                assert label in ("original",kind) and previous in ("original",kind,None)
                text=(BASE/group/key/"workload.py").read_bytes()
                signature=sha256(text+b"\0"+raw).hexdigest()
                tag=[group,key,kind,size,seed+i,n,h,label,previous,signature]
                yield tag,fn,fast,args,raw


def plan(turn):
    rng=Random(9892554)
    rows=list(problems())
    assert len(rows)==120
    for mode in MODES:
        tasks=[]
        for tag,*extras in rows:
            order=[]
            for _ in range(BLOCKS):
                block=[0,1]
                if mode=="call":
                    block.append(2)
                if tag[0]=="transfer":
                    block.append(3)
                rng.shuffle(block)
                order.extend(block)
            tasks.append(([mode,*tag],order if turn==1 else order[::-1],*extras))
        rng.shuffle(tasks)
        yield from tasks if turn==1 else tasks[::-1]


def setup(base):
    sources={}
    for route in ("new","old"):
        dest=base/route/"speedups"
        dest.mkdir(parents=True)
        sources[route]={}
        for file in FILES:
            root=BASE.parents[2]/"speedups"
            if file in ("loops.py","_loop_plan.py"):
                root=BASE/("initial" if route=="old" else "release035")
            copyfile(root/file,dest/file)
            sources[route][file]=sha256((dest/file).read_bytes()).hexdigest()
    commands={}
    for mode in ("empty","prepared"):
        (base/mode).mkdir()
        for group in GROUPS:
            for key in NAMES:
                for k in ((0,1,3) if group=="transfer" else (0,1)):
                    root="old" if k==3 else "new"
                    commands[mode,group,key,k]=[sys.executable,"-IBS","-bb","-X","pycache_prefix="+str(base/mode),
                        "-c",PROGRAMS[min(k,1)],str(BASE/group/key),str(base/root)]
    for tag,fn,fast,args,raw in problems():
        group,key,kind,size=tag[:4]
        if size!="medium":
            continue
        want=(str(fast(*args))+"\n").encode("ascii")
        for k in ((0,1,3) if group=="transfer" else (0,1)):
            cmd=commands["prepared",group,key,k].copy()
            cmd[1]="-IS"
            p=run(cmd,input=raw,stdout=PIPE,stderr=PIPE,check=True)
            assert p.stdout==want and not p.stderr
    for name,count in (("workload",48),("_loop_plan",2)):
        assert len(list((base/"prepared").rglob(name+".*.pyc")))==count
    return commands,sources


def record(turn,dest):
    tasks=list(plan(turn))
    with TemporaryDirectory() as folder,dest.open("x",encoding="ascii") as f:
        base=Path(folder)
        commands,sources=setup(base)
        print(json.dumps(dict(turn=turn,version=platform.python_version(),machine=platform.machine(),
                              system=platform.system(),sources=sources)),file=f,flush=True)
        answers={}
        for pos,(tag,order,fn,fast,args,raw) in enumerate(tasks):
            mode,group,key,kind,size=tag[:5]
            mark=(group,key,size)
            if mark not in answers:
                value=fn(*args)
                assert type(value) is int and fast(*args)==value
                answers[mark]=value
            want=answers[mark]
            expected=(str(want)+"\n").encode("ascii")
            times=[]
            for k in order:
                if mode=="call":
                    if k==0:
                        t=perf_counter_ns()
                        got=fn(*args)
                    elif k==1:
                        t=perf_counter_ns()
                        got=accelerate(fn)(*args)
                    elif k==2:
                        t=perf_counter_ns()
                        got=fast(*args)
                    else:
                        t=perf_counter_ns()
                        got=initial(fn)(*args)
                    elapsed=perf_counter_ns()-t
                    assert type(got) is int and got==want,(tag,k,got,want)
                else:
                    cmd=commands[mode,group,key,k]
                    t=perf_counter_ns()
                    p=run(cmd,input=raw,stdout=PIPE,stderr=PIPE)
                    elapsed=perf_counter_ns()-t
                    assert p.returncode==0 and p.stdout==expected and not p.stderr,(tag,k,p.stdout,p.stderr)
                times.append(elapsed)
            print(json.dumps([tag,str(want),times],separators=(",",":")),file=f,flush=True)
            if (pos+1)%120==0:
                print("Verified",mode,turn,"for 120 jobs",flush=True)
        assert len(answers)==120 and not any((base/"empty").rglob("*.pyc"))


def replay(turn):
    lines=(HERE/f"measurements/first-{turn}.jsonl").read_bytes().splitlines()
    head=json.loads(lines[0])
    assert head["turn"]==turn and head["system"]=="Darwin" and head["machine"]=="arm64"
    assert head["version"].startswith("3.13." if turn==1 else "3.15.")
    previous=json.loads((BASE/f"measurements/ordinary-{turn}.jsonl").read_bytes().splitlines()[0])
    assert head["sources"]["old"]==previous["sources"]
    assert set(head["sources"]["new"])==set(FILES)
    assert [k for k in FILES if head["sources"]["old"][k]!=head["sources"]["new"][k]]==["loops.py","_loop_plan.py"]
    for value in head["sources"]["new"].values():
        assert len(bytes.fromhex(value))==32
    result={}
    counts={"call":0,"empty":0,"prepared":0}
    answers={}
    for (tag,order,fn,fast,args,raw),line in zip(plan(turn),lines[1:],strict=True):
        actual,value,times=json.loads(line)
        assert actual==tag and len(times)==len(order) and all(type(x) is int and x>0 for x in times)
        mode,group,key,kind,size=tag[:5]
        if (group,key,size) not in answers:
            answers[group,key,size]=str(fast(*args))
        assert answers[group,key,size]==value and (group,mode,key,size) not in result
        medians={METHODS[k]:median(x for j,x in zip(order,times) if j==k) for k in set(order)}
        result[group,mode,key,size]=dict(kind=kind,route=tag[-3],previous=tag[-2],**medians)
        counts[mode]+=len(times)
    assert len(answers)==120 and len(result)==360
    assert counts=={"call":1224,"empty":864,"prepared":864},counts
    return head,result


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--turn",type=int,choices=(1,2),required=True)
    p.add_argument("--dest",type=Path,required=True)
    args=p.parse_args()
    record(args.turn,args.dest)
