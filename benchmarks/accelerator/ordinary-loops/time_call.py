"""Charge for analysis and dispatch on every first call and process launch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import runpy
from shutil import copyfile
from statistics import median
from subprocess import PIPE,run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check import FAMILIES,NAMES,load,accelerate,loop_method

SIZES=("small","medium","large")
LENGTHS=(8,200000,1000000)
GRIDS=((3,4),(640,480),(1600,1200))
SEED=8320759
METHODS=("original","first","wrapped")
MODES=("call","empty","prepared")
BLOCKS=3
FILES=("__init__.py","loops.py","_loop_plan.py","formula.py","_formula_reference.py",
       "_formula_common.py","_formula_fast.py","_quartic.py","paired.py","_paired.py",
       "grid.py","_grid.py","piecewise.py","rounded.py")
PREFIX="""import json,sys
sys.path[:0]=sys.argv[1:3]
from workload import total
args=json.loads(sys.stdin.buffer.read())
"""
PROGRAMS = (PREFIX+"print(total(*args))", PREFIX+"""from speedups.loops import accelerate
print(accelerate(total)(*args))""")


def problems():
    for i,(key,kind) in enumerate(zip(NAMES,FAMILIES["transfer"],strict=True)):
        app=load("transfer",key)
        fn=app["total"]
        fast=accelerate(fn)
        for j,size in enumerate(SIZES):
            n,h = GRIDS[j] if kind=="grid" else (LENGTHS[j],480)
            seed=SEED+i
            args=app["generate"](seed,n,h)
            assert args==app["generate"](seed,n,h) and type(args) is tuple
            assert all(type(x) is int for x in args)
            encoded=json.dumps(args,separators=(",",":")).encode("ascii")
            label=loop_method(fast,*args)
            assert label in (kind,"original")
            stamp=sha256((HERE/"transfer"/key/"workload.py").read_bytes()+b"\0"+encoded).hexdigest()
            yield [key,kind,size,seed,n,h,label,stamp],fn,fast,args,encoded


def plan(turn):
    jobs=list(problems())
    assert len(jobs)==72
    rng=Random(173259)
    for mode in MODES:
        current=[]
        for tag,*values in jobs:
            order=[]
            for _ in range(BLOCKS):
                block=list(range(3 if mode=="call" else 2))
                rng.shuffle(block)
                order.extend(block)
            current.append(([mode,*tag],order if turn==1 else order[::-1],*values))
        rng.shuffle(current)
        yield from current if turn==1 else current[::-1]


def setup(base):
    package=base/"lib"/"speedups"
    package.mkdir(parents=True)
    root=HERE.parents[2]/"speedups"
    for file in FILES:
        source = HERE/"initial" if file in ("loops.py","_loop_plan.py") else root
        copyfile(source/file,package/file)
    commands={}
    for mode in ("empty","prepared"):
        (base/mode).mkdir()
        for key in NAMES:
            for k,program in enumerate(PROGRAMS):
                commands[mode,key,k]=[sys.executable,"-IBS","-bb","-X","pycache_prefix="+str(base/mode),
                     "-c",program,str(HERE/"transfer"/key),str(base/"lib")]
    # Prepare the bytecode by separate, untimed launches, including the
    # arithmetic module chosen by each application on the middle size.
    for tag,fn,fast,args,raw in problems():
        if tag[2]!="medium":
            continue
        key=tag[0]
        for k in (0,1):
            cmd=commands["prepared",key,k].copy()
            cmd[1]="-IS"
            out=run(cmd,input=raw,check=True,stdout=PIPE,stderr=PIPE)
            assert not out.stderr and out.stdout==(str(fast(*args))+"\n").encode("ascii")
    assert len(list((base/"prepared").rglob("workload.*.pyc")))==24
    assert len(list((base/"prepared").rglob("_loop_plan.*.pyc")))==1
    return commands


def record(turn,dest):
    jobs=list(plan(turn))
    with TemporaryDirectory() as temp,dest.open("x",encoding="ascii") as log:
        base=Path(temp)
        commands=setup(base)
        meta=dict(turn=turn,version=platform.python_version(),system=platform.system(),cpu=platform.machine(),
                  sources={name:sha256((base/"lib/speedups"/name).read_bytes()).hexdigest() for name in FILES})
        print(json.dumps(meta,separators=(",",":")),file=log,flush=True)
        answers={}
        for pos,(tag,order,fn,fast,args,raw) in enumerate(jobs):
            mode,key,kind,size=tag[:4]
            if (key,size) not in answers:
                # These direct results also cover larger examples than the
                # separate small-input oracle. Do not include them in timing.
                value=fn(*args)
                assert type(value) is int and value==fast(*args)
                answers[key,size]=value
            want=answers[key,size]
            expected=(str(want)+"\n").encode("ascii")
            durations=[]
            for k in order:
                if mode=="call":
                    if k==0:
                        start=perf_counter_ns()
                        result=fn(*args)
                    elif k==1:
                        start=perf_counter_ns()
                        result=accelerate(fn)(*args)
                    else:
                        start=perf_counter_ns()
                        result=fast(*args)
                    elapsed=perf_counter_ns()-start
                    assert type(result) is int and result==want,(tag,k,result,want)
                else:
                    cmd=commands[mode,key,k]
                    start=perf_counter_ns()
                    p=run(cmd,input=raw,stdout=PIPE,stderr=PIPE)
                    elapsed=perf_counter_ns()-start
                    assert p.returncode==0 and not p.stderr and p.stdout==expected,(tag,k,p.stdout,p.stderr)
                durations.append(elapsed)
            print(json.dumps([tag,str(want),durations],separators=(",",":")),file=log,flush=True)
            if pos%72==71:
                print("Verified",mode,"pass",turn,"for 72 inputs",flush=True)
        assert len(answers)==72 and not any((base/"empty").rglob("*.pyc"))


def replay(turn):
    rows=(HERE/f"measurements/ordinary-{turn}.jsonl").read_bytes().splitlines()
    head=json.loads(rows[0])
    assert head["turn"]==turn and head["system"]=="Darwin" and head["cpu"]=="arm64"
    assert head["version"].startswith("3.13." if turn==1 else "3.15.")
    assert list(head["sources"])==list(FILES) and all(len(bytes.fromhex(h))==32 for h in head["sources"].values())
    data={}
    answers={}
    for (meta,order,fn,fast,args,raw),line in zip(plan(turn),rows[1:],strict=True):
        tag,want,times=json.loads(line)
        assert tag==meta and len(times)==len(order) and all(type(t) is int and t>0 for t in times)
        mode,key,kind,size=meta[:4]
        assert (mode,key,size) not in data
        if (key,size) not in answers:
            answers[key,size]=str(fast(*args))
        assert want==answers[key,size]
        data[mode,key,size]=dict(route=tag[-2],kind=kind,
            **{METHODS[k]:median(t for i,t in zip(order,times) if i==k) for k in set(order)})
    assert len(data)==216 and len(answers)==72
    return head,data


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--turn",type=int,choices=(1,2),required=True)
    p.add_argument("--dest",type=Path,required=True)
    args=p.parse_args()
    record(args.turn,args.dest)
