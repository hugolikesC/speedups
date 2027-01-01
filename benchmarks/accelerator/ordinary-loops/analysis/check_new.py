"""Compare exact returns, exceptions and argument changes on the original loops."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE),str(HERE.parents[2])]
from release035.loops import accelerate,loop_method
from release035 import _loop_plan

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
FAMILIES = {"applications":("rate","rounded","paired","grid")*6,
            "further":tuple("rate rounded paired grid rounded rate grid paired paired grid rate rounded grid paired rounded rate rate grid rounded paired paired rounded grid rate".split()),
            "transfer":tuple("rounded grid rate paired grid rate paired rounded paired rounded grid rate rate paired rounded grid rounded rate grid paired grid rounded paired rate".split())}


def load(group,key):
    assert group in FAMILIES or group=="cases"
    assert key in NAMES
    return runpy.run_path(str(HERE/group/key/("cases.py" if group=="cases" else "workload.py")))


def typed(value):
    t=type(value)
    if t is dict:
        value=[(typed(k),typed(v)) for k,v in value.items()]
    elif t is list or t is tuple:
        value=[typed(v) for v in value]
    elif t is float:
        value=value.hex()
    return t,value


def capture(fn,args,kw):
    args,kw=deepcopy((args,kw))
    try:
        result=("value",typed(fn(*args,**kw)))
    except Exception as e:
        result=("error",type(e))
    return result,typed(args),typed(kw)


def compatibility():
    totals=Counter()
    # Run once with the shipped policy. Repeat with the tiny-loop cutoff
    # disabled so arithmetic and exception details cannot hide behind it.
    threshold=_loop_plan._SMALL
    try:
        for limit in (threshold,0):
            _loop_plan._SMALL=limit
            for key in NAMES:
                group=load("cases",key)
                cases=list(group["cases"]())
                assert len(cases)>=12
                wrapped={}
                for j,(fn,args,kw) in enumerate(cases):
                    if fn not in wrapped:
                        wrapped[fn]=accelerate(fn)
                    actual=capture(wrapped[fn],args,kw)
                    expect=capture(fn,args,kw)
                    assert actual==expect, (key,j,fn.__name__,actual,expect)
                    category=loop_method(wrapped[fn],*args,**kw)
                    totals["normal" if limit else "forced"]+=1
                    if category!="original":
                        totals["shortcuts" if limit else "exercised"]+=1
                    if limit and expect[0][0]=="error":
                        totals["errors"]+=1
    finally:
        _loop_plan._SMALL=threshold
    print("Compatibility",dict(totals))


def applications():
    for group,shapes in FAMILIES.items():
        counts=Counter()
        for i,(key,kind) in enumerate(zip(NAMES,shapes,strict=True)):
            app=load(group,key)
            calc=accelerate(app["total"])
            for seed in (81731,471044,3948513):
                for n,h in ((0,0),(1,3),(8,4),(31,29),(97,14),(1013,3)):
                    args=app["generate"](seed+i,n,h)
                    assert args==app["generate"](seed+i,n,h)
                    assert type(args) is tuple and all(type(t) is int for t in args)
                    direct=app["total"](*args)
                    check=app["check"](*args)
                    actual=calc(*args)
                    assert type(actual) is type(direct) is type(check) is int and check==actual==direct,(
                        group,key,seed,n,h,actual,direct,check)
                    name=loop_method(calc,*args)
                    assert name in ("original",kind),(group,key,name,kind)
                    counts[name]+=1
        print(group, sum(counts.values()), dict(counts))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    compatibility()
    applications()
