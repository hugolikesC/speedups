"""Test a revised size limit after the previous 64 by 64 regression."""
from argparse import ArgumentParser
from importlib.util import spec_from_file_location,module_from_spec
import json
from math import prod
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
import parts_confirm

SIZES=(1,2,4,5,8,12,16,32,63,64,65,96,128,1024)
SHAPES=((1,64),(64,1),(3,80),(80,3),(8,128),(128,8),(16,256),(256,16))


def setup():
    baseline=parts_confirm.setup()
    one,short,middle,full=map(parts.load,("tAE","tBD","tV","sBU"))
    def revised(tables,edges,expr):
        lengths=tuple(map(len,tables))
        if max(lengths)<=8:
            count=prod(lengths)
            if count<=1:
                return one(tables,edges,expr)
            if count<=16:
                return short(tables,edges,expr)
            if count<=256:
                return middle(tables,edges,expr)
        return full(tables,edges,expr)
    baseline["C"]=revised
    return baseline


def load(code):
    if code not in parts.ALL:
        raise ValueError(code)
    path=HERE/"boundary"/code/"workload.py"
    spec=spec_from_file_location("extra_"+code,path)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def specs():
    for j,k in enumerate(parts.ALL):
        d=2 if j<12 else 3+j%3
        for n in SIZES:
            yield k,(n,)*d,257353+j
        if d==2:
            for shape in SHAPES:
                yield k,shape,257353+j


def order(turn):
    numbers=list(range(432))
    Random(271801).shuffle(numbers)
    return numbers if turn==1 else numbers[::-1]


def methods(shape):
    return "ABCFD" if prod(shape)<=4096 else "ABCF"


def plan(i,shape,turn):
    rng=Random(747713+i)
    out=[]
    for _ in range(9):
        block=list(methods(shape))
        rng.shuffle(block)
        out.extend(block)
    return "".join(out if turn==1 else out[::-1])


def make(spec):
    code,shape,seed=spec
    app=load(code)
    names,edges,expr=check._parse(app.SOURCE)
    assert len(names)==len(shape) and any(e[2]!="*" for e in edges)
    data=app.generate(seed,max(shape))
    assert set(data)==set(names)
    for name,n in zip(names,shape):
        assert len(data[name])==max(shape)
        data[name]=data[name][:n]
    tables=tuple(data[name] for name in names)
    args=tables,edges,expr
    value=check.Accelerator(verify=True).sum_query(app.SOURCE,data)
    if "D" in methods(shape):
        assert app.direct(data)==value
    job=dict(code=code,shape=list(shape),seed=seed,digest=parts.signature(args),answer=parts.signature(value))
    return job,value,args,(app.direct,(data,))


def run(opts):
    manifest=confirm.seal(HERE/"boundary")
    assert manifest==(HERE/"BOUNDARY.txt").read_text().strip()
    functions=setup()
    meta=dict(python=platform.python_version(),turn=opts.turn,manifest=manifest,
              system=platform.system(),arch=platform.machine())
    tasks=list(specs())
    assert len(tasks)==432
    with opts.dest.open("x",encoding="ascii") as stream:
        print(json.dumps(meta),file=stream)
        for number,i in enumerate(order(opts.turn),1):
            spec=tasks[i]
            job,expected,args,direct=make(spec)
            seq=plan(i,spec[1],opts.turn)
            ns=[]
            for mode in seq:
                fn,a=direct if mode=="D" else (functions[mode],args)
                start=perf_counter_ns()
                ans=fn(*a)
                elapsed=perf_counter_ns()-start
                assert type(ans) is int and ans==expected,(mode,job)
                assert elapsed>0
                ns.append(elapsed)
            assert parts.signature(args)==job["digest"]
            print(json.dumps(dict(id=i,job=job,sequence=seq,ns=ns),separators=(",",":")),file=stream,flush=True)
            if number%48==0:
                print(number,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("dest",type=Path)
    run(p.parse_args())
