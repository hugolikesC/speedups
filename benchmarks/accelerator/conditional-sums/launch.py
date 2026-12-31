"""First use of a conditional sum, including its checked formula reader."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from speedups._conditional import read
from speedups.accelerator import Accelerator

NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]
READERS=["Public",*NAMES[:12]]
SIZES=(8,4096,200000,10**15)
REVISION="cdfeb9f47e436c0b51c556b76bc3bbd15b2a363c"


def load(folder,key):
    file={"new":"workload","specialists":"specialist","challenges":"stress",
          "rejections":"stress","readers":"reader"}[folder]
    spec=spec_from_file_location(folder+"_"+key,HERE/folder/key/(file+".py"))
    value=module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def manifest():
    files=[]
    for name in sorted(NAMES):
        for file in ("README.md","check.py","workload.py"):
            key=f"{name}/{file}"
            files.append(f"{sha256((HERE/'new'/key).read_bytes()).hexdigest()}  {key}\n")
    return sha256("".join(files).encode("ascii")).hexdigest()


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest()


def functions():
    return {"Public":read,**{name:load("readers",name).parse for name in NAMES[:12]}}


def test_readers(readers):
    assert manifest()==(HERE/"RESERVED.txt").read_text().strip()
    for name in NAMES[:12]:
        cases=load("challenges",name).cases()
        assert len(cases)==8
        for label,source,params,expected in cases:
            for code,reader in readers.items():
                before=params.copy()
                got=reader(source,params)
                assert got==expected and params==before,(name,label,code)
    for name in NAMES:
        cases=load("rejections",name)
        assert len(cases.cases())==8 and len(cases.positive())==2
        for label,source,params in cases.cases():
            try:
                read(source,params)
            except (ValueError,TypeError):
                continue
            raise AssertionError((name,label))
        for label,source,params,expected in cases.positive():
            assert Accelerator(verify=True).conditional_sum(source,params)==expected,(name,label)


def specs():
    for n in SIZES:
        for i,k in enumerate(NAMES):
            yield k,n,615793+i


def order(turn):
    ids=list(range(96))
    Random(456017).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def methods(n):
    return "AMTX"+("D" if n<10**15 else "")


def sequence(i,keys,blocks,turn):
    rng=Random(623079+47*i+blocks)
    out=[]
    for _ in range(blocks):
        row=list(keys)
        rng.shuffle(row)
        out.extend(row)
    return out if turn==1 else out[::-1]


def inputs(spec,check=True):
    key,n,seed=spec
    app=load("new",key)
    params=app.generate(seed,n)
    source=app.SOURCE
    tree=read(source,params)
    assert tree[0]==n and params==app.generate(seed,n)
    expected=Accelerator(verify=True).piecewise_sum(*tree)
    expert=load("specialists",key)
    assert expert.solve(params)==expected,(key,n)
    if check and n<=200000:
        assert app.direct(params)==expected,(key,n)
    record=dict(name=key,n=n,seed=seed,size=len(source),input=digest((source,params)),
                tree=digest(tree),answer=digest(expected))
    return record,source,params,tree,app,expert,expected


def run(turn,dest):
    readers=functions()
    test_readers(readers)
    jobs=list(specs())
    meta=dict(turn=turn,revision=REVISION,manifest=manifest(),python=platform.python_version(),
              machine=platform.machine(),system=platform.system())
    with dest.open("x",encoding="ascii") as f:
        print(json.dumps(meta,separators=(",",":")),file=f)
        for rank,i in enumerate(order(turn),1):
            spec=jobs[i]
            rec,source,params,tree,app,expert,expected=inputs(spec,False)
            codes=sequence(i,methods(spec[1]),5,turn)
            calls={"A":lambda:Accelerator().conditional_sum(source,params),
                   "M":lambda:Accelerator(strategy="direct").conditional_sum(source,params),
                   "D":lambda:app.direct(params),"T":lambda:Accelerator().piecewise_sum(*tree),
                   "X":lambda:expert.solve(params)}
            times=[]
            for name in codes:
                fn=calls[name]
                start=perf_counter_ns()
                actual=fn()
                ns=perf_counter_ns()-start
                assert type(actual) is int and actual==expected and ns>0,(i,name)
                times.append(ns)
            seq=sequence(i,READERS,3,turn)
            ns=[]
            for name in seq:
                fn=readers[name]
                start=perf_counter_ns()
                actual=fn(source,params)
                elapsed=perf_counter_ns()-start
                assert actual==tree and elapsed>0,(i,name)
                ns.append(elapsed)
            assert digest((source,params))==rec["input"]
            r=dict(job=rec,id=i,order=codes,ns=times,readers=seq,read_ns=ns)
            print(json.dumps(r,separators=(",",":")),file=f,flush=True)
            if not rank%12:
                print(rank,flush=True)


def check():
    readers=functions()
    test_readers(readers)
    print("Checked 96 reader examples plus 192 rejections and 48 corrections")
    for i,spec in enumerate(specs()):
        rec,s,p,t,*_=inputs(spec,False)
        for name,fn in readers.items():
            try:
                assert fn(s,p)==t
            except Exception as error:
                raise RuntimeError((i,spec,name)) from error
    print("Checked 96 application jobs")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2),nargs="?")
    p.add_argument("dest",type=Path,nargs="?")
    args=p.parse_args()
    if args.turn is None:
        check()
    else:
        run(args.turn,args.dest)
