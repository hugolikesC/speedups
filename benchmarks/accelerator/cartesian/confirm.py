"""Collect the preselected formula comparisons using only complete calls."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import platform
import random
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref
from screen import digest

SPEC = {"D":"AE","G":"AM","R":"AN","V":"AS","AA":"AY","AE":"BD","AM":"BH","AN":"BJ","AS":"BO","AY":"BP","BD":"BQ","BH":"BT","BJ":"BU","BO":"BW","BP":"BY","BQ":"CI","BT":"CJ","BU":"CO","BW":"CR","BY":"D","CI":"G","CJ":"R","CO":"V","CR":"AA"}
ASSIGNED = {app:k for k,app in SPEC.items()}
MANIFEST = "b4071285f8d31c8c5107913208fd9cf6bed0c2bd28d3efa9b95183f04ea93701"
SIZES = (4, 96, 8192)


def seal(root):
    manifest = []
    for k in sorted(ref.NAMES):
        for name in ("README.md","check.py","workload.py"):
            rel = k+"/"+name
            manifest.append(sha256((root/rel).read_bytes()).hexdigest()+"  "+rel+"\n")
    return sha256("".join(manifest).encode("ascii")).hexdigest()


def specs():
    for folder,base in (("applications",8119301),("new",9119301)):
        for n in SIZES:
            for i,k in enumerate(ref.NAMES):
                yield (folder,k,n,base+37*n+i)


def schedule(turn):
    tasks=list(range(144))
    random.Random(471190).shuffle(tasks)
    return tasks if turn==1 else tasks[::-1]


def modes(folder,name,n,seed):
    return "BCR"+("X" if folder=="applications" else "")+("D" if n==4 else "")


def order(i, spec, turn):
    rng=random.Random(940211+i)
    out=[]
    for j in range(7):
        row=list(modes(*spec))
        rng.shuffle(row)
        out.extend(row)
    return "".join(out if turn==1 else out[::-1])


def input_data(i,spec):
    folder,k,n,seed=spec
    args=ref.load(folder,k).generate(seed,n)
    terms=ref.validate(*args)
    rows=tuple(map(len,args[0]))
    combinations=prod(rows)
    truth=ref.oracle(*args)
    if n==4:
        assert combinations<=100000 and ref.brute(*args)==truth
    info=dict(id=i,folder=folder,name=k,size=n,seed=seed,rows=list(rows),terms=terms,
              choices=combinations,source=digest(args),answer=digest(truth))
    return info,args,truth


def run(options):
    if not options.known:
        assert seal(HERE/"new")==MANIFEST
    functions = {"B":ref.load("python","BH").solve, "C":ref.load("python","CR").solve,
                 "R":ref.oracle, "D":ref.brute}
    experts = {a:ref.load("specialists",code).solve for a,code in ASSIGNED.items()}
    turn=options.turn
    batch=list(specs())
    with options.dest.open("x",encoding="ascii") as out:
        print(json.dumps(dict(turn=turn,python=platform.python_version(),reserved=MANIFEST,
                              arch=platform.machine(),system=platform.system())),file=out,flush=True)
        for step,i in enumerate(schedule(turn),1):
            spec=batch[i]
            if options.known and spec[0]!="applications":
                continue
            info,args,truth=input_data(i,spec)
            seq=order(i,spec,turn)
            if spec[0]=="applications":
                functions["X"]=experts[spec[1]]
            ns=[]
            for mode in seq:
                fn=functions[mode]
                start=perf_counter_ns()
                v=fn(*args)
                elapsed=perf_counter_ns()-start
                assert type(v) is int and v==truth and elapsed>0,(i,spec,mode)
                ns.append(elapsed)
                del v
            assert digest(args)==info["source"]
            print(json.dumps(dict(job=info,sequence=seq,ns=ns),separators=(",",":")),file=out,flush=True)
            print(step,i,spec[0],spec[1],spec[2],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("turn",type=int,choices=(1,2))
    parser.add_argument("dest",type=Path)
    parser.add_argument("--known",action="store_true",help="smoke test on known programs only")
    run(parser.parse_args())
