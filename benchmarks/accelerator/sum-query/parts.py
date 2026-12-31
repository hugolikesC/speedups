"""Evaluate low-setup components on the already public sum-query examples."""
import argparse
import json
from hashlib import sha256
from math import prod
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check
from speedups._moments import solve as independent
from speedups._groups import solve as grouped

ALL = tuple(check.NAMES)
SIZES = (1,2,4,8,64,1024)
BINS = ("one","sixteen","short","tiny","regular","large")
LABELS = ("applications","new","corpus")


def common(tables,edges,expr):
    if not all(tables):
        return 0
    if all(e[2]=="*" for e in edges):
        return independent(tables,expr)
    return sum(value for _,_,value in grouped(tables,edges,0,expr))


def band(tables):
    count = prod(map(len,tables))
    if count <= 4096 and all(len(t)<=128 for t in tables):
        return "one" if count<=1 else "sixteen" if count<=16 else "short" if count<=256 else "tiny"
    return "regular" if max(map(len,tables))<=128 else "large"


def paths(key):
    if key=="parse":
        return ["standard"]+["p"+k for k in ALL[12:]]
    return ["standard"]+["s"+k for k in ALL]+(
        ["t"+k for k in ALL[:12]] if key in BINS[:4] else [])


def load(code,parser=False):
    if code=="standard":
        return check._parse if parser else common
    kind = {"p":"parsers","t":"tiny","s":"scalar"}[code[0]]
    candidate = check.load(kind,code[1:])
    return candidate.parse if parser else candidate.solve


def signature(obj):
    return sha256(repr(obj).encode("ascii")).hexdigest()


def queries():
    for folder in LABELS:
        for k in ALL:
            app = check.load(folder,k)
            yield folder+"/"+k, app.SOURCE


def inputs(n,k):
    app = check.load("applications",k)
    names,edges,expr = check._parse(app.SOURCE)
    data = app.generate(739937+ALL.index(k)+11*n,n)
    return tuple(data[name] for name in names),edges,expr


def check_more(partial):
    parsers = {c:load(c,True) for c in paths("parse")[1:]}
    solvers = {c:load(c) for c in paths("one")[1:]
               if not partial or c[0]!="s" or check.available("scalar",c[1:])}
    valid = 0
    totals = dict.fromkeys(solvers,0)

    def exercise(target,args,expected):
        assert type(expected) is int and common(*args)==expected
        key = band(args[0])
        for code,f in solvers.items():
            if code[0]=="t" and key not in BINS[:4]:
                continue
            try:
                value = f(*args)
            except Exception as exc:
                raise RuntimeError((target,code)) from exc
            assert type(value) is int and value==expected,(target,code,value,expected)
            totals[code]+=1

    for label,src in queries():
        answer = check._parse(src)
        for code,f in parsers.items():
            assert f(src)==answer,(label,code)
        valid+=1
    for label,src,data,expected in check.small():
        names,edges,expr = check._parse(src)
        tables = tuple(data[n] for n in names)
        exercise(label,(tables,edges,expr),expected)
    for n in (1,2,4,8,64,256):
        for k in ALL:
            args = inputs(n,k)
            app = check.load("applications",k)
            names = check._parse(app.SOURCE)[0]
            data = dict(zip(names,args[0]))
            answer = check.load("specialists",k).solve(data)
            if n<=8:
                assert app.direct(data)==answer
            exercise((k,n),args,answer)
    print(valid,"valid sources across",len(parsers),"readers")
    print(totals)


def jobs():
    for label,src in queries():
        yield label,"parse",signature(src),(src,),check._parse(src)
    for n in SIZES:
        for k in ALL:
            args = inputs(n,k)
            expected = common(*args)
            yield f"{k}/{n}",band(args[0]),signature(args),args,expected


def plan(i,key):
    rng = Random(781897+i)
    codes = paths(key)
    out = []
    for _ in range(5):
        rng.shuffle(codes)
        out.extend(codes)
    return out


def run(dest):
    readers = {code:load(code,True) for code in paths("parse")}
    functions = {code:load(code) for code in paths("one")}
    with dest.open("x",encoding="ascii") as f:
        print(json.dumps(dict(python=platform.python_version())),file=f)
        for i,(label,key,sig,args,expected) in enumerate(jobs()):
            table = readers if key=="parse" else functions
            ns = []
            for code in plan(i,key):
                fun = table[code]
                start = perf_counter_ns()
                value = fun(*args)
                elapsed = perf_counter_ns()-start
                assert value==expected and type(value) is type(expected), (label,code)
                assert elapsed>0
                ns.append(elapsed)
            rec = [label,key,sig,signature(expected),ns]
            print(json.dumps(rec,separators=(",",":")),file=f,flush=True)
            if (i+1)%24==0:
                print(i+1,label,flush=True)


def rank(src,regenerate):
    lines = src.read_bytes().splitlines()
    assert len(lines)==217
    truth = iter(jobs()) if regenerate else None
    labels = [f"{folder}/{k}" for folder in LABELS for k in ALL]+[f"{k}/{n}" for n in SIZES for k in ALL]
    results = {key:{c:0 for c in paths(key)} for key in ("parse",*BINS)}
    counts = dict.fromkeys(results,0)
    for i,line in enumerate(lines[1:]):
        label,key,sig,out,ns = json.loads(line)
        assert label==labels[i] and (key=="parse")== (i<72)
        assert len(bytes.fromhex(sig))==len(bytes.fromhex(out))==32
        assert all(type(t) is int and t>0 for t in ns)
        if truth:
            a,b,c,_,expected = next(truth)
            assert [a,b,c,signature(expected)]==[label,key,sig,out]
        codes = plan(i,key)
        assert len(codes)==len(ns)
        counts[key]+=1
        for c in paths(key):
            results[key][c]+=median(t for m,t in zip(codes,ns) if c==m)
    return counts,{key:sorted((v,c) for c,v in entries.items()) for key,entries in results.items()}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path,nargs="?")
    p.add_argument("--check",action="store_true")
    p.add_argument("--partial",action="store_true")
    p.add_argument("--measure",action="store_true")
    p.add_argument("--inputs",action="store_true")
    opts = p.parse_args()
    if opts.check:
        check_more(opts.partial)
    if opts.measure:
        run(opts.dest)
    if opts.dest:
        counts,results = rank(opts.dest,opts.inputs)
        for label,values in results.items():
            baseline = dict((k,v) for v,k in values)["standard"]
            print(label,counts[label],baseline,values[:4])
