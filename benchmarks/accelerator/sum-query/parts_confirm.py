"""Measure a one-call choice among scalar solvers on a fresh set of expressions."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import parts
import check
import confirm

M=HERE/"measurements"
TEST_SIZES=(1,2,4,64,1024)
CHOICES={"parse":"pBW","one":"tAE","sixteen":"tBD","short":"tV","tiny":"tV",
         "regular":"sBW","large":"sBU"}


def validate():
    counts,ranks=parts.rank(M/"parts-313.jsonl",False)
    assert all(counts[k] and ranks[k][0][1]==v for k,v in CHOICES.items())
    assert confirm.seal(HERE/"reserved")== (HERE/"PARTS.txt").read_text().strip()


def setup():
    by_band={k:parts.load(v) for k,v in CHOICES.items() if k!="parse"}
    def selected(tables,edges,expr):
        return by_band[parts.band(tables)](tables,edges,expr)
    return {"A":selected,"B":parts.common,"F":by_band["large"],
            "P":parts.load(CHOICES["parse"],True),"R":check._parse}


def load(code):
    assert code in parts.ALL
    p=HERE/"reserved"/code/"workload.py"
    spec=spec_from_file_location("reserved_"+code,p)
    m=module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


def specs():
    for n in (0,*TEST_SIZES):
        for i,code in enumerate(parts.ALL):
            yield code,n,360811+i


def order(turn):
    ids=list(range(144))
    Random(302483).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def methods(n):
    if n==0:
        return "PR"
    return "ABFD" if n<=4 else "ABF"


def plan(i,n,turn):
    order=[]
    rng=Random(146723+i)
    for _ in range(11):
        block=list(methods(n))
        rng.shuffle(block)
        order.extend(block)
    return "".join(order if turn==1 else order[::-1])


def build(spec):
    code,n,seed=spec
    app=load(code)
    names,edges,expr=check._parse(app.SOURCE)
    assert 2<=len(names)<=5 and any(e[2]!="*" for e in edges)
    if n:
        data=app.generate(seed,n)
        assert set(data)==set(names)
        tables=tuple(data[name] for name in names)
        assert all(len(t)==n for t in tables)
        args=(tables,edges,expr)
        key=parts.band(tables)
        result=check.Accelerator(verify=True).sum_query(app.SOURCE,data)
        if n<=4:
            assert app.direct(data)==result
        direct=(app.direct,(data,))
    else:
        args=(app.SOURCE,)
        key="parse"
        result=(names,edges,expr)
        direct=None
    metadata=dict(name=code,n=n,seed=seed,count=len(names),key=key,choices=n**len(names) if n else 0,
                  source=parts.signature(args),answer=parts.signature(result))
    return metadata,args,result,direct


def run(opts):
    validate()
    fs=setup()
    cases=list(specs())
    meta=dict(turn=opts.turn,python=platform.python_version(),system=platform.system(),arch=platform.machine(),
              manifest=confirm.seal(HERE/"reserved"))
    with opts.dest.open("x",encoding="ascii") as out:
        print(json.dumps(meta),file=out)
        for step,i in enumerate(order(opts.turn),1):
            job=cases[i]
            j,args,truth,direct=build(job)
            seq=plan(i,job[1],opts.turn)
            times=[]
            for mode in seq:
                f,a=direct if mode=="D" else (fs[mode],args)
                start=perf_counter_ns()
                observed=f(*a)
                dt=perf_counter_ns()-start
                assert type(observed) is type(truth) and observed==truth,(i,mode)
                assert dt>0
                times.append(dt)
            assert parts.signature(args)==j["source"]
            row=dict(id=i,job=j,sequence=seq,ns=times)
            print(json.dumps(row,separators=(",",":")),file=out,flush=True)
            if step%24==0:
                print(step,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("dest",type=Path)
    run(p.parse_args())
