"""Generate cross-language checks and development inputs for exact updates."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from random import Random
import json
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"periodic"
sys.path.insert(0,str(BASE))
import model
import check
sys.path.insert(0,str(HERE.parents[2]))
from speedups.periodic import advance

ALL=tuple(model.NAMES)
BIG=ALL[:12]
TRY=ALL[12:]
TIMES=(12,4096,200000,10**15)


def digest(raw):
    return sha256(raw).hexdigest()


def packed(data):
    return json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")


def load(folder,k):
    if k not in ALL:
        raise ValueError(k)
    path=HERE/folder/k/("stress.py" if folder=="challenges" else "workload.py")
    spec=spec_from_file_location("steps_"+folder+k,path)
    mod=module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod


def problem(i,key,args,expected=None,plan=ALL):
    model.validate(*args)
    answer=model.oracle(*args)
    model.typed(args[0],answer)
    if expected is not None:
        model.typed(args[0],expected)
        assert answer==expected,(key,args,expected,answer)
    if args[2]<256:
        assert model.direct(*args)==answer
    assert advance(*args)==answer
    return dict(id=i,label=key,state=args[0],schedule=args[1],ticks=args[2],
                answer=tuple(str(x) for x in answer),order=plan)


def validation():
    i=0
    for group in (check.small_cases(True),check.long_cases()):
        for label,args in group:
            yield problem(i,label,args)
            i+=1
    assert i==640
    # Check precise transitions out of signed 64-bit range under both signs.
    for n in range(64):
        value=(-1 if n%2 else 1)*(1000000-n*53)
        drift=(-1 if n%4<2 else 1)*(1000000-13*n)
        ticks=((1<<63)-abs(value))//abs(drift)+n%5-2
        args=((value,),(((1,drift),),),ticks)
        yield problem(i,"drift-"+str(n),args,(value+drift*ticks,))
        i+=1
    assert i==704


def stress(partial=False):
    i=0
    for k in ALL:
        if partial and not (HERE/"challenges"/k).is_dir():
            continue
        rows=list(load("challenges",k).cases())
        assert len(rows)==len({r[0] for r in rows})==8
        for label,state,schedule,ticks,answer in rows:
            yield problem(i,k+"/"+label,(state,schedule,ticks),answer)
            i+=1
    if not partial:
        assert i==192


def dev_specs():
    for ticks in TIMES:
        for i,k in enumerate(ALL):
            yield k,ticks,811713+i


def order(i):
    rng=Random(305027+i)
    plan=[]
    for _ in range(5):
        group=list(ALL)
        rng.shuffle(group)
        plan.extend(group)
    return plan


def dev():
    for i,(k,ticks,seed) in enumerate(dev_specs()):
        args=model.load("applications",k).generate(seed,ticks)
        expected=model.load("specialists",k).advance(*args)
        yield problem(i,k+"-"+str(ticks),args,expected,order(i))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("set",choices=("validation","stress","dev"))
    p.add_argument("dest",type=Path)
    p.add_argument("--partial",action="store_true")
    args=p.parse_args()
    items={"validation":validation(), "stress":stress(args.partial), "dev":dev()}
    with args.dest.open("xb") as f:
        for example in items[args.set]:
            f.write(packed(example)+b"\n")
