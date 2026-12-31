"""Compare 24 assignment readers on valid, familiar input."""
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

import check

SIZES = ("applications","generated")


def examples():
    for k in ref.NAMES:
        app=ref.load("applications",k)
        yield k,app.NAMES,app.SOURCE
    for i,(names,source) in enumerate(check.simple()):
        if i%5==1 and i<360:
            yield str(i),names,source


def prepared():
    for key,names,source in examples():
        yield (source,names)


def digest(data):
    return sha256(repr(data).encode("ascii")).hexdigest()


def schedule():
    return [(key,SIZES[int(key.isdigit())],i) for i,(key,*_) in enumerate(examples())]


def order(index):
    rng = random.Random(712891+index)
    plan = []
    for _ in range(3):
        row = list(ref.NAMES)
        rng.shuffle(row)
        plan.extend(row)
    return plan


def make(dest):
    functions = {k:ref.load("readers",k).parse for k in ref.NAMES}
    with dest.open("x", encoding="ascii") as f:
        print(json.dumps(dict(python=platform.python_version())),file=f,flush=True)
        for index,((code,n,seed),args) in enumerate(zip(schedule(), prepared())):
            expected = ref.oracle(*args)
            signature = digest((args,expected))
            ns = []
            for candidate in order(index):
                fun = functions[candidate]
                start = perf_counter_ns()
                actual = fun(*args)
                elapsed = perf_counter_ns()-start
                assert ref.compiled(actual) and actual==expected, (candidate,index)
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
    tasks=list(prepared()) if inputs else ()
    for i,(line,spec) in enumerate(zip(raw[1:],schedule())):
        code,n,seed,sig,ns = json.loads(line)
        assert (code,n,seed)==spec and len(sig)==64
        assert len(ns)==72 and all(type(t) is int and t>0 for t in ns)
        if inputs:
            args = tasks[i]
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
