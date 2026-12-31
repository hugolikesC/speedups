"""Collect one-call timings from the locked arithmetic body comparison."""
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
SCALES={"short":12, "middle":4096, "large":200000, "long":10**15}


def manifest():
    parts = []
    for name in sorted(ref.NAMES):
        for fn in ("README.md","check.py","workload.py"):
            path = f"{name}/{fn}"
            h = sha256((HERE/"new"/path).read_bytes()).hexdigest()
            parts.append(f"{h}  {path}\n")
    return sha256("".join(parts).encode("ascii")).hexdigest()


def specs():
    for folder,base in (("applications",819160),("new",360441)):
        for scale in SCALES:
            for j,k in enumerate(ref.NAMES):
                yield folder,k,scale,base+j


def methods(job):
    folder,_,scale,_ = job
    return "ABM"+("D" if scale!="long" else "")+("X" if folder=="applications" else "")


def order(turn):
    ids = list(range(192))
    Random(701908).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def plan(i,job,turn):
    rng = Random(201873+i)
    out = []
    for _ in range(5):
        block = list(methods(job))
        rng.shuffle(block)
        out.extend(block)
    return "".join(out if turn==1 else out[::-1])


def generate(job):
    folder,name,scale,seed = job
    app = ref.load(folder,name)
    ticks = SCALES[scale]
    source,names = app.SOURCE,app.NAMES
    state = app.generate(seed)
    args = source,names,state,ticks
    matrix = ref.oracle(source,names)
    expected = ref._reference(state,(matrix,),ticks)
    assert ref.typed(expected) and expected==ref.advance(state,(matrix,),ticks)
    record=dict(folder=folder,name=name,scale=scale,seed=seed,d=len(state),ticks=ticks,
                size=len(source),lines=source.count("\n")+1,
                problem=screen.digest(args),answer=screen.digest(expected))
    return args,expected,record,app.direct


def measure(args):
    digest = manifest()
    assert digest == (HERE/"RESERVED.txt").read_text().strip()
    ranking = screen.rank(DEVELOP)
    a,b = ranking[0][1],ranking[1][1]
    readers = dict(A=ref.load("readers",a).parse, B=ref.load("readers",b).parse, M=ref.oracle)
    meta = dict(python=platform.python_version(),system=platform.system(),machine=platform.machine(),
                turn=args.turn,selected=a,runner=b,manifest=digest)
    cases = list(specs())
    with args.dest.open("x",encoding="ascii") as out:
        print(json.dumps(meta,separators=(",",":")),file=out,flush=True)
        for rank,i in enumerate(order(args.turn),1):
            job = cases[i]
            inp,ans,rec,direct = generate(job)
            seq = plan(i,job,args.turn)
            funs = {k:(ref.evaluate,(reader,*inp)) for k,reader in readers.items()}
            funs["D"] = direct,inp[2:]
            if "X" in seq:
                funs["X"] = ref.load("specialists",job[1]).advance,inp[2:]
            ns = []
            for method in seq:
                fn,params = funs[method]
                start = perf_counter_ns()
                value = fn(*params)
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
