"""Validate whole formula packets with and without the native executable."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import runpy
from subprocess import PIPE,run
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[4]
sys.path[:0]=[str(BASE),str(ROOT)]
from expressions import generated,canonical,NAMES
from planning import load,SEEDS
from speedups.formula import sum_formula,_read
from speedups._formula_reference import read as reference

MODEL=runpy.run_path(str(BASE.parent/"examples.py"))


def plain(text,params):
    route,args=reference(text.strip(),params)
    assert (route,args)==_read(text,params)
    value=MODEL["checked"]((route,args))
    assert value==sum_formula(text,params)
    if params["n"]<=80 and params.get("h",0)<=80:
        assert value==MODEL["direct"](text.strip(),params)
    return route,value


def requests():
    for k,query,p,answer in MODEL["known"]():
        kind,want=plain(query,p)
        assert answer==want
        yield ("known",k),kind,query,p,want
    for group,name,i,query,p in generated():
        kind,want=plain(query,p)
        yield (group,name,i),kind,query,p,want
    for i,key in enumerate(NAMES):
        app,expert=load(key)
        for seed in SEEDS:
            for n,h in ((0,0),(1,5),(8,7),(41,29),(113,61),(640,480)):
                query,p=app["generate"](seed+i,n,h)
                kind,want=plain(query,p)
                assert want==expert(p)==app["direct"](p)
                yield ("planning",key,seed,n),kind,query,p,want
        make=runpy.run_path(str(HERE/"vectors"/key/"cases.py"))["cases"]
        for seed in (281965+i,619955+i):
            batch=list(make(seed))
            assert 36<=len(batch)<=64 and batch==list(make(seed)),(key,seed,len(batch))
            assert len(set(canonical(t) for t in batch))==len(batch),(key,seed)
            for j,(query,p) in enumerate(batch):
                try:
                    kind,want=plain(query,p)
                except Exception:
                    print("Check",key,seed,j,query,p,flush=True)
                    raise
                yield ("varied",key,seed,j),kind,query,p,want


def check_packet(binary,items):
    data=b"".join(canonical(["formula",q,p])+b"\n" for _,_,q,p,_ in items)
    expected=b"".join((str(v)+"\n").encode() for *_,v in items)
    out=run([binary,"-"],input=data,stdout=PIPE,stderr=PIPE,timeout=30)
    if out.returncode or out.stderr or out.stdout!=expected:
        if len(items)>1:
            cut=len(items)//2
            check_packet(binary,items[:cut])
            check_packet(binary,items[cut:])
        raise AssertionError((len(items),items[0],out.returncode,out.stderr[:280],out.stdout[:160]))


def verify(binary=None):
    groups=Counter()
    kinds=Counter()
    small=0
    batch=[]
    for item in requests():
        label,kind,query,p,want=item
        assert type(want) is int
        small+=int(p["n"]<=80 and p.get("h",0)<=80)
        groups[label[0]]+=1
        kinds[kind]+=1
        batch.append(item)
        if len(batch)==128:
            if binary:
                check_packet(binary,batch)
            batch=[]
    if batch and binary:
        check_packet(binary,batch)
    print("Checked",dict(groups),dict(kinds),"pointwise",small,"native",bool(binary),flush=True)
    return groups,kinds,small


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("packet",type=Path,nargs="?")
    opts=ap.parse_args()
    verify(opts.packet.resolve() if opts.packet else None)
