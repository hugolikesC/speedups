"""Charge for analysis and dispatch on every first call and process launch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import PIPE,run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_forms import BASE,ROOT,NAMES,SECTIONS,GRIDS,arguments,load,accelerate,loop_method

SIZES=("small","medium","large")
LENGTHS=(8,200000,1000000)
CELLS=((3,4),(640,480),(1600,1200))
SEEDS=(25130577,61029911)
METHODS=("original","first")
MODES=("call","empty","prepared")
BLOCKS=3
FILES=("__init__.py","loops.py","_loop_plan.py","_loop_forms.py","formula.py","_formula_reference.py",
       "_formula_common.py","_formula_fast.py","_quartic.py","paired.py","_paired.py",
       "grid.py","_grid.py","piecewise.py","rounded.py")
PREFIX="""import json,sys
sys.path[:0]=sys.argv[1:3]
from workload import total
args=json.loads(sys.stdin.buffer.read())
"""
PROGRAMS = (PREFIX+"print(total(*args))", PREFIX+"""from speedups.loops import accelerate
print(accelerate(total)(*args))""")


def problems(turn):
    for group in SECTIONS:
        for i,key in enumerate(NAMES):
            kinds=("running","generator") if group=="expressions" else ("amount","condition")
            kind=kinds[i//12]
            app=load(group,key)
            fn=app["total"]
            fast=accelerate(fn)
            for j,size in enumerate(SIZES):
                n,h=CELLS[j] if group=="expressions" and key in GRIDS else (LENGTHS[j],480)
                seed=SEEDS[turn-1]+i
                args=arguments(group,app,seed,n,h)
                encoded=json.dumps(args,separators=(",",":")).encode("ascii")
                label=loop_method(fast,*args)
                src=BASE/group/"applications"/key/"workload.py"
                stamp=sha256(src.read_bytes()+b"\0"+encoded).hexdigest()
                yield [group,key,kind,size,seed,n,h,label,stamp],fn,fast,args,encoded


def plan(turn):
    jobs=list(problems(turn))
    assert len(jobs)==144
    rng=Random(1216173)
    for mode in MODES:
        current=[]
        for tag,*values in jobs:
            order=[]
            for _ in range(BLOCKS):
                block=[0,1]
                rng.shuffle(block)
                order.extend(block)
            current.append(([mode,*tag],order if turn==1 else order[::-1],*values))
        rng.shuffle(current)
        yield from current if turn==1 else current[::-1]


def module(file):
    # Replay the exact 0.36 sources even when the installed package evolves.
    if file in ("loops.py","_loop_plan.py","_loop_forms.py"):
        return BASE/"release036"/file
    return ROOT/"speedups"/file


def setup(base):
    package=base/"lib"/"speedups"
    package.mkdir(parents=True)
    for file in FILES:
        copyfile(module(file),package/file)
    commands={}
    for mode in ("empty","prepared"):
        (base/mode).mkdir()
        for group in SECTIONS:
            for key in NAMES:
                for k,program in enumerate(PROGRAMS):
                    commands[mode,group,key,k]=[sys.executable,"-IBS","-bb","-X","pycache_prefix="+str(base/mode),
                         "-c",program,str(BASE/group/"applications"/key),str(base/"lib")]
    for tag,fn,fast,args,raw in problems(1):
        if tag[3]!="medium":
            continue
        group,key=tag[:2]
        for k in (0,1):
            cmd=commands["prepared",group,key,k].copy()
            cmd[1]="-IS"
            out=run(cmd,input=raw,stdout=PIPE,stderr=PIPE)
            assert out.returncode==0 and not out.stderr and out.stdout==(str(fast(*args))+"\n").encode("ascii"),(key,out)
    assert len(list((base/"prepared").rglob("workload.*.pyc")))==48
    assert len(list((base/"prepared").rglob("_loop_forms.*.pyc")))==1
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
            mode,group,key,kind,size=tag[:5]
            if (group,key,size) not in answers:
                # These direct results also cover larger examples than the
                # separate small-input oracle. Do not include them in timing.
                value=fn(*args)
                assert type(value) is int and value==fast(*args)
                answers[group,key,size]=value
            want=answers[group,key,size]
            expected=(str(want)+"\n").encode("ascii")
            durations=[]
            for k in order:
                if mode=="call":
                    if k==0:
                        start=perf_counter_ns()
                        result=fn(*args)
                    else:
                        start=perf_counter_ns()
                        result=accelerate(fn)(*args)
                    elapsed=perf_counter_ns()-start
                    assert type(result) is int and result==want,(tag,k,result,want)
                else:
                    cmd=commands[mode,group,key,k]
                    start=perf_counter_ns()
                    p=run(cmd,input=raw,stdout=PIPE,stderr=PIPE)
                    elapsed=perf_counter_ns()-start
                    assert p.returncode==0 and not p.stderr and p.stdout==expected,(tag,k,p.stdout,p.stderr)
                durations.append(elapsed)
            print(json.dumps([tag,str(want),durations],separators=(",",":")),file=log,flush=True)
            if pos%48==47:
                print("Verified",mode,"pass",turn,"through input",(pos%144)+1,"of 144",flush=True)
        assert len(answers)==144 and not any((base/"empty").rglob("*.pyc"))


def replay(version,turn):
    rows=(HERE/f"measurements/forms-{version}-{turn}.jsonl").read_bytes().splitlines()
    head=json.loads(rows[0])
    assert head["turn"]==turn and head["system"]=="Darwin" and head["cpu"]=="arm64"
    assert version in ("313","315") and head["version"].startswith(f"3.{version[1:]}.")
    assert list(head["sources"])==list(FILES) and all(len(bytes.fromhex(h))==32 for h in head["sources"].values())
    data={}
    answers={}
    for (meta,order,fn,fast,args,raw),line in zip(plan(turn),rows[1:],strict=True):
        tag,want,times=json.loads(line)
        assert tag==meta and len(times)==len(order) and all(type(t) is int and t>0 for t in times)
        mode,group,key,kind,size=meta[:5]
        assert (mode,group,key,size) not in data
        if (group,key,size) not in answers:
            answers[group,key,size]=str(fast(*args))
        assert want==answers[group,key,size]
        data[mode,group,key,size]=dict(route=tag[-2],kind=kind,
            **{METHODS[k]:median(t for i,t in zip(order,times) if i==k) for k in set(order)})
    assert len(data)==432 and len(answers)==144
    return head,data


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--turn",type=int,choices=(1,2),required=True)
    p.add_argument("--dest",type=Path,required=True)
    args=p.parse_args()
    args.dest.mkdir(exist_ok=True,parents=True)
    version=f"{sys.version_info.major}{sys.version_info.minor}"
    record(args.turn,args.dest/f"forms-{version}-{args.turn}.jsonl")
