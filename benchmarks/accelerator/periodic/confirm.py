"""Collect one-call timings from the locked repeated-update comparison."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref
import screen

M = HERE/"measurements"
DEVELOP = M/"screen.jsonl"
HORIZONS = (12, 4096, 200000, 10**15)


def manifest():
    parts = []
    for name in sorted(ref.NAMES):
        for fn in ("README.md","check.py","workload.py"):
            path = f"{name}/{fn}"
            h = sha256((HERE/"new"/path).read_bytes()).hexdigest()
            parts.append(f"{h}  {path}\n")
    return sha256("".join(parts).encode("ascii")).hexdigest()


def specs():
    for folder,base in (("applications",672073),("new",368351)):
        for ticks in HORIZONS:
            for j,k in enumerate(ref.NAMES):
                yield folder,k,ticks,base+j


def methods(job):
    folder,_,ticks,_ = job
    return "ABM"+("D" if ticks<=200000 else "")+("X" if folder=="applications" else "")


def order(turn):
    ids = list(range(192))
    Random(371839).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def plan(i,job,turn):
    rng = Random(793133+i)
    out = []
    for _ in range(7):
        block = list(methods(job))
        rng.shuffle(block)
        out.extend(block)
    return "".join(out if turn==1 else out[::-1])


def generate(job):
    folder,name,ticks,seed = job
    app = ref.load(folder,name)
    args = app.generate(seed,ticks)
    ref.validate(*args)
    assert args[-1]==ticks
    assert app.generate(seed,0)[:2] == args[:2]
    expected = ref.oracle(*args)
    ref.typed(args[0],expected)
    record = dict(folder=folder,name=name,ticks=ticks,seed=seed,dimension=len(args[0]),
                  period=len(args[1]),state=screen.digest(args[:2]),answer=screen.digest(expected),
                  bits=max(abs(x).bit_length() for x in expected))
    return args,expected,record,app.direct


def measure(args):
    digest = manifest()
    assert digest == (HERE/"RESERVED.txt").read_text().strip()
    ranking = screen.rank(DEVELOP)
    a,b = ranking[0][1],ranking[1][1]
    solvers = dict(A=ref.load("python",a).advance, B=ref.load("python",b).advance, M=ref.oracle)
    meta = dict(python=platform.python_version(),system=platform.system(),machine=platform.machine(),
                turn=args.turn,selected=a,runner=b,manifest=digest)
    cases = list(specs())
    with args.dest.open("x",encoding="ascii") as out:
        print(json.dumps(meta,separators=(",",":")),file=out,flush=True)
        for rank,i in enumerate(order(args.turn),1):
            job = cases[i]
            inp,ans,rec,direct = generate(job)
            seq = plan(i,job,args.turn)
            funs = dict(solvers,D=direct)
            if "X" in seq:
                funs["X"] = ref.load("specialists",job[1]).advance
            ns = []
            for method in seq:
                fn = funs[method]
                start = perf_counter_ns()
                value = fn(*inp)
                elapsed = perf_counter_ns()-start
                ref.typed(inp[0],value)
                assert elapsed>0 and value==ans,(i,method,value,ans)
                ns.append(elapsed)
            assert screen.digest(inp[:2])==rec["state"]
            row = dict(id=i,job=rec,sequence=seq,ns=ns)
            print(json.dumps(row,separators=(",",":")),file=out,flush=True)
            if rank%12==0:
                print(rank,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("dest",type=Path)
    measure(p.parse_args())
