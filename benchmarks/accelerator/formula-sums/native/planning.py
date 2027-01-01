"""Check hand-written controls and both Python formula implementations."""
from collections import Counter
from pathlib import Path
from random import Random
import runpy
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[3])]
from expressions import NAMES
from speedups.formula import _read,sum_formula
from speedups._formula_reference import read as reference
from speedups.accelerator import Accelerator

FAMILIES=("rate","rounded","paired","grid")
SEEDS=(226301,11931813)


def load(key):
    app=runpy.run_path(str(HERE/"examples"/key/"workload.py"))
    expert=runpy.run_path(str(HERE/"specialists"/key/"specialist.py"))
    return app,expert["total"]


def verify():
    engine=Accelerator(verify=True)
    totals=Counter()
    for i,key in enumerate(NAMES):
        rng=Random(201321+i)
        app,expert=load(key)
        for seed in (0,7,13689,5537+i,*SEEDS):
            for n,h in ((0,0),(1,1),(0,13),(5,0),(1,11),(3,4),(23,46),(119,61),(8,9),
                        (rng.randrange(20,150),rng.randrange(1,80))):
                expr,p=app["generate"](seed,n,h)
                copy=p.copy()
                assert (expr,p)==app["generate"](seed,n,h)
                assert p["n"]==n and p.get("h",h)==h
                route,args=_read(expr,p)
                assert (route,args)==reference(expr,p) and route==FAMILIES[i//6],(key,route)
                answers=[app["direct"](p),experiment(expert,p),sum_formula(expr,p),engine.sum_formula(expr,p)]
                assert p==copy and all(type(a) is int and a==answers[0] for a in answers),(key,n,h,p,answers)
                totals[route]+=1
        for seed in SEEDS:
            for n,h in ((200000,480),(1000000,1200)) if i<18 else ((640,480),(1600,1200)):
                source,p=app["generate"](seed+i,n,h)
                ex=experiment(expert,p)
                want=engine.sum_formula(source,p)
                assert type(ex) is int and ex==want,(key,seed,n,h,ex,want)
                totals["large"]+=1
    print("Independent planning calculations",dict(totals),flush=True)


def experiment(expert,params):
    original=params.copy()
    answer=expert(params)
    assert params==original
    return answer


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    verify()
