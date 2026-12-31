"""Compare initial and revised one-call Python batch kernels without process startup."""
from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure

COUNTS=(1,8,32,128)
SPECS=[(key,n,735933+i) for n in COUNTS for i,key in enumerate(measure.NAMES)]


def order(turn):
    idx=list(range(96))
    Random(316182).shuffle(idx)
    return idx if turn==1 else idx[::-1]


def plan(turn,i):
    rng=Random(811274+i)
    codes=[]
    for _ in range(7):
        row=list("ADX")
        rng.shuffle(row)
        codes.extend(row)
    return "".join(codes if turn==1 else codes[::-1])


def job(i):
    key,n,seed=SPECS[i]
    app=measure.single.load(HERE/"new"/key/"workload.py")
    a=measure.single.load(HERE/"variants"/key/"fast.py")
    x=measure.single.load(HERE/"specialists"/key/"specialist.py")
    inputs=app.generate(seed,n)
    def direct(items):
        return tuple(app.direct(*item) for item in items)
    want=direct(inputs)
    return inputs,want,dict(A=a.solve,D=direct,X=x.solve)


def run(turn,path):
    with path.open("xb") as out:
        out.write(measure.packed(dict(turn=turn,python=platform.python_version(),machine=platform.machine()))+b"\n")
        for i in order(turn):
            inp,want,methods=job(i)
            fingerprint=measure.digest(measure.packed((inp,want)))
            seq=plan(turn,i)
            ns=[]
            for m in seq:
                fn=methods[m]
                start=perf_counter_ns()
                value=fn(inp)
                elapsed=perf_counter_ns()-start
                assert value==want and elapsed>0,(i,m)
                ns.append(elapsed)
            assert fingerprint==measure.digest(measure.packed((inp,want)))
            out.write(measure.packed(dict(id=i,spec=SPECS[i],digest=fingerprint,seq=seq,ns=ns))+b"\n")


def verify(turn,inputs=False):
    lines=(HERE/"measurements"/f"variants-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==97
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["machine"]=="arm64"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    rows={}
    for i,line in zip(order(turn),lines[1:]):
        item=json.loads(line)
        assert item["id"]==i and tuple(item["spec"])==SPECS[i] and i not in rows
        assert item["seq"]==plan(turn,i) and len(item["ns"])==21
        assert all(type(t) is int and t>0 for t in item["ns"])
        assert len(bytes.fromhex(item["digest"]))==32
        if inputs:
            inp,want,methods=job(i)
            assert item["digest"]==measure.digest(measure.packed((inp,want)))
            assert all(fn(inp)==want for fn in methods.values())
        item["t"]={k:median(v for m,v in zip(item["seq"],item["ns"]) if k==m) for k in "ADX"}
        rows[i]=item
    return [rows[i] for i in range(96)]


def report(inputs=False):
    a,b=verify(1,inputs),verify(2)
    for x,y in zip(a,b):
        assert x["seq"]==y["seq"][::-1] and x["digest"]==y["digest"]
    lines=["# Is there work left to remove after startup?","",
           "[Original packet experiment](RESULTS.md) · [Code](variants.py) · [First pass](measurements/variants-1.jsonl) · "
           "[Reverse pass](measurements/variants-2.jsonl)","",
           "These are in-process Python calls with immutable jobs already decoded. All 24 application families are familiar. "
           "The new seeds are fixed across sizes. A is a second hand-written batch solver, X the original specialist and D the "
           "ordinary application code. These are independent alternatives for each application. No choice was made after timing.","",
           "Both passes ran on the same Apple Silicon Mac using CPython 3.13 and 3.15. Within each batch, count all setup, result "
           "construction and calculation after entry. Exclude imports, interpreter startup, generating and parsing inputs, and checking "
           "the answers. Each method ran in seven interleaved blocks per batch, with both orders reversed on the second pass. "
           "All 4,032 calls returned the expected answers. The ratio divides each rival’s sum of job medians by the sum for A. "
           "A ratio above one favors A. Each row compares 24 jobs.","",
           "| Pass | Requests | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |",
           "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate((a,b),1):
        for n in COUNTS:
            g=[r["t"] for r in rows if r["spec"][1]==n]
            for k in "DX":
                x=sum(t["A"] for t in g)
                y=sum(t[k] for t in g)
                ratios=[t[k]/t["A"] for t in g]
                wins=sum(v>1 for v in ratios)
                ties=ratios.count(1)
                lines.append(f"| {turn} | {n} | {k} | {x/1e6:.4f} | {y/1e6:.4f} | {y/x:.3f}× | {wins} | "
                             f"{ties} | {24-wins-ties} | {min(ratios):.3f}× | {max(ratios):.3f}× |")
    lines.extend(["","## Individual job medians in microseconds","",
                  "| Application | Size | A first | X first | D first | A second | X second | D second |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for x,y in zip(a,b):
        key,n,_=x["spec"]
        vals=[f'{r["t"][k]/1000:.3f}' for r in (x,y) for k in "AXD"]
        lines.append(f"| [{key}](variants/{key}/README.md) | {n} | "+" | ".join(vals)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("verify","report","measure"))
    p.add_argument("--turn",type=int,choices=(1,2))
    p.add_argument("--dest",type=Path)
    p.add_argument("--inputs",action="store_true")
    args=p.parse_args()
    if args.mode=="measure":
        run(args.turn,args.dest)
    elif args.mode=="verify":
        assert report(args.inputs).encode()==(HERE/"VARIANTS.md").read_bytes()
        print("Verified 4,032 batch calls")
    else:
        print(report(),end="")
