"""Collect one-call timings from the locked deterministic workflow comparison."""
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
SCALES = {"short":(24,3,6), "single":(8192,1,10**15), "middle":(4096,64,4096),
          "large":(4096,128,16384), "batch":(8192,1024,10**15)}


def manifest():
    parts = []
    for name in sorted(ref.NAMES):
        for fn in ("README.md","check.py","workload.py"):
            path = f"{name}/{fn}"
            h = sha256((HERE/"new"/path).read_bytes()).hexdigest()
            parts.append(f"{h}  {path}\n")
    return sha256("".join(parts).encode("ascii")).hexdigest()


def specs():
    for folder,base in (("applications",817749),("new",464839)):
        for scale in SCALES:
            for j,k in enumerate(ref.NAMES):
                yield folder,k,scale,base+j


def methods(job):
    folder,_,scale,_ = job
    return ("ABM"+("R" if scale!="batch" else "")
            +("D" if scale in ("short","middle","large") else "")
            +("X" if folder=="applications" else ""))


def order(turn):
    ids = list(range(240))
    Random(607947).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def plan(i,job,turn):
    rng = Random(208763+i)
    out = []
    for _ in range(5):
        block = list(methods(job))
        rng.shuffle(block)
        out.extend(block)
    return "".join(out if turn==1 else out[::-1])


def generate(job):
    folder,name,scale,seed = job
    app = ref.load(folder,name)
    n,m,horizon=SCALES[scale]
    args=app.generate(seed,n,m,horizon)
    ref.validate(*args)
    assert len(args[0])==n and len(args[-1])==m and args[-1][0][1]==horizon
    assert all(horizon//2<=t<=horizon for _,t in args[-1])
    expected=ref.oracle(*args)
    assert ref.typed(expected) and ref.second(args,expected)
    record=dict(folder=folder,name=name,scale=scale,seed=seed,n=n,m=m,horizon=horizon,
                steps=sum(t for _,t in args[-1]),problem=screen.digest(args),answer=screen.digest(expected))
    return args,expected,record,app.direct


def measure(args):
    digest = manifest()
    assert digest == (HERE/"RESERVED.txt").read_text().strip()
    ranking = screen.rank(DEVELOP)
    a,b = ranking[0][1],ranking[1][1]
    solvers = dict(A=ref.load("python",a).solve, B=ref.load("python",b).solve, M=ref.oracle,R=ref.orbit)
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
                funs["X"] = ref.load("specialists",job[1]).solve
            ns = []
            for method in seq:
                fn = funs[method]
                start = perf_counter_ns()
                value = fn(*inp)
                elapsed = perf_counter_ns()-start
                assert ref.typed(value)
                assert elapsed>0 and value==ans,(i,method,value,ans)
                ns.append(elapsed)
            assert screen.digest(inp)==rec["problem"]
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
