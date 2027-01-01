"""Test generator sums, running values and remainders, including rejected calls."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=BASE.parents[2]
sys.path[:0]=[str(ROOT),str(BASE)]
from release036.loops import accelerate,loop_method
from release036 import _loop_plan
from speedups.accelerator import Accelerator
from release035.loops import loop_method as previous

NAMES=tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SECTIONS=("expressions","remainders")
GRIDS=("BQ","BW","CI")


def load(group,key,cases=False):
    assert group in SECTIONS and key in NAMES
    part,name=("cases","cases.py") if cases else ("applications","workload.py")
    return runpy.run_path(str(BASE/group/part/key/name))


def typed(value):
    t=type(value)
    if t is dict:
        value=[(typed(k),typed(v)) for k,v in value.items()]
    elif t in (list,tuple):
        value=[typed(v) for v in value]
    elif t is float:
        value=value.hex()
    return t,value


def capture(fn,args,kw):
    args,kw=deepcopy((args,kw))
    try:
        result=("value",typed(fn(*args,**kw)))
    except Exception as exc:
        result=("error",type(exc))
    return result,typed(args),typed(kw)


def compatibility(group):
    totals=Counter()
    threshold=_loop_plan._SMALL
    try:
        for cutoff in (threshold,0):
            _loop_plan._SMALL=cutoff
            for key in NAMES:
                examples=list(load(group,key,True)["cases"]())
                assert len(examples)>=(12 if group=="expressions" else 18),key
                wrapped={}
                for j,(fn,args,kw) in enumerate(examples):
                    if fn not in wrapped:
                        wrapped[fn]=accelerate(fn)
                    expect=capture(fn,args,kw)
                    actual=capture(wrapped[fn],args,kw)
                    assert actual==expect,(group,key,j,fn.__name__,actual,expect)
                    kind=loop_method(wrapped[fn],*args,**kw)
                    totals["calls" if cutoff else "no_cutoff"]+=1
                    if kind!="original":
                        totals["shortcuts" if cutoff else "exercised"]+=1
                    if cutoff and expect[0][0]=="error":
                        totals["exceptions"]+=1
    finally:
        _loop_plan._SMALL=threshold
    print(group,"compatibility",dict(totals),flush=True)
    return dict(totals)


def arguments(group,app,seed,n,h):
    given=(seed,n,h) if group=="expressions" else (seed,n)
    args=app["generate"](*given)
    assert args==app["generate"](*given)
    assert type(args) is tuple and all(type(v) is int for v in args)
    return args


def applications(group):
    counts=Counter()
    checked=Accelerator(verify=True)
    for i,key in enumerate(NAMES):
        app=load(group,key)
        fn=app["total"]
        fast=accelerate(fn)
        for seed in (791,33014,519131,7188314):
            for n,h in ((0,0),(1,4),(3,4),(8,4),(31,29),(411,7),(1000,13)):
                args=arguments(group,app,seed+i,n,h)
                val=fn(*args)
                expected=app["check"](*args)
                result=fast(*args)
                assert type(val) is type(expected) is type(result) is int
                assert val==expected==result==checked.run_loop(fn,*args),(group,key,seed,n,h)
                counts[loop_method(fast,*args)]+=1
    print(group,"application checks",dict(counts),flush=True)


def broader():
    info=runpy.run_path(str(BASE/"broader"/"check.py"))
    snapshots=[]
    for seed in info["SEEDS"]:
        counts=Counter()
        for key in NAMES:
            app,_,_=info["load"](key)
            fn=app["total"]
            wrapped=accelerate(fn)
            for n in (64,100000):
                args,_=info["prepare"](app,seed,n)
                before=previous(fn,*args)
                after=loop_method(wrapped,*args)
                assert capture(fn,args,{})==capture(wrapped,args,{}),(key,seed,n)
                if n==100000:
                    counts[before,after]+=1
        snapshots.append(sorted((a,b,v) for (a,b),v in counts.items()))
    print("Broader tasks, old and new",snapshots,flush=True)
    return snapshots


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    for group in SECTIONS:
        compatibility(group)
        applications(group)
    broader()
