"""Pick an exact solver using only the known applications."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref

SIZES = { "tiny": (16,1,8), "single": (2048,1,10**15),
          "medium": (2048,128,4096), "batch": (4096,512,10**15) }


def digest(data):
    return sha256(repr(data).encode("ascii")).hexdigest()


def schedule():
    return [(k,n,420971+i) for n in SIZES for i,k in enumerate(ref.NAMES)]


def order(index):
    rng = random.Random(964371+index)
    plan = []
    for _ in range(3):
        row = list(ref.NAMES)
        rng.shuffle(row)
        plan.extend(row)
    return plan


def make(dest):
    functions = {k:ref.load("python",k).solve for k in ref.NAMES}
    with dest.open("x", encoding="ascii") as f:
        print(json.dumps(dict(python=platform.python_version())),file=f,flush=True)
        for index,(code,n,seed) in enumerate(schedule()):
            args = ref.load("applications",code).generate(seed,*SIZES[n])
            ref.validate(*args)
            expected = ref.oracle(*args)
            assert ref.second(args,expected)
            signature = digest((args,expected))
            ns = []
            for candidate in order(index):
                fun = functions[candidate]
                start = perf_counter_ns()
                actual = fun(*args)
                elapsed = perf_counter_ns()-start
                assert ref.typed(actual) and actual==expected, (candidate,index)
                assert elapsed>0
                ns.append(elapsed)
            assert digest((args,expected))==signature
            row = [code,n,seed,signature,ns]
            print(json.dumps(row,separators=(",",":")),file=f,flush=True)
            print(index+1,code,n,flush=True)


def rank(src, inputs=False):
    raw = src.read_bytes().splitlines()
    assert len(raw)==1+len(schedule())
    results = {k: {n:0 for n in SIZES} for k in ref.NAMES}
    for i,(line,spec) in enumerate(zip(raw[1:],schedule())):
        code,n,seed,sig,ns = json.loads(line)
        assert (code,n,seed)==spec and len(sig)==64
        assert len(ns)==72 and all(type(t) is int and t>0 for t in ns)
        if inputs:
            args = ref.load("applications",code).generate(seed,*SIZES[n])
            assert digest((args,ref.oracle(*args)))==sig
        plan = order(i)
        for k in ref.NAMES:
            readings = [v for m,v in zip(plan,ns) if m==k]
            assert len(readings)==3
            results[k][n]+=median(readings)
    return sorted((sum(v.values()),key,list(v.values())) for key,v in results.items())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--measure",action="store_true")
    parser.add_argument("--inputs",action="store_true")
    opts=parser.parse_args()
    if opts.measure:
        make(opts.dest)
    for total,code,t in rank(opts.dest,opts.inputs):
        print(code,round(total/1e6,3),*(round(x/1e6,3) for x in t))
