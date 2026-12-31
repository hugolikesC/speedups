"""Generate cross-language checks and development inputs for deterministic weighted walks."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from random import Random
import json
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"workflow-steps"
sys.path.insert(0,str(BASE))
import model
NAMES=tuple(model.NAMES)
ENGINES=NAMES[:12]
ALL=tuple(kind+k for kind in "sr" for k in ENGINES)
SIZES={"tiny":(16,1,8),"single":(2048,1,10**15),
       "middle":(2048,128,4096),"batch":(4096,512,10**15)}


def digest(raw):
    return sha256(raw).hexdigest()


def packed(data):
    return json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")


def load(folder,k):
    if k not in NAMES:
        raise ValueError(k)
    path=HERE/folder/k/("stress.py" if folder=="challenges" else "workload.py")
    spec=spec_from_file_location("routes_"+folder+k,path)
    mod=module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod


def problem(i,label,args,plan=ALL):
    model.validate(*args)
    answer=model.oracle(*args)
    assert model.typed(answer) and model.second(args,answer)
    return dict(id=i,label=label,raw=packed(args).decode("ascii"),
                expected=tuple((str(x),str(z)) for x,z in answer),order=plan)


def validation():
    rng=Random(1315419)
    for i in range(410):
        n=1+i%127
        nxt=tuple(rng.randrange(n) for _ in range(n))
        cost=tuple(rng.choice((-10**6,0,10**6,rng.randrange(-1000000,1000001))) for _ in range(n))
        times=(0,1,2,3,n-1,n,n+1,10**15-1,10**15,rng.randrange(10**15))
        q=tuple((rng.randrange(n),rng.choice(times)) for _ in range(i%45))
        yield problem(i,"random-"+str(i),(nxt,cost,q+q[:2]))


def stress():
    i=0
    for k in NAMES:
        for label,nxt,cost,queries,expected in model.load("challenges",k).cases():
            assert model.oracle(nxt,cost,queries)==expected
            yield problem(i,k+"-"+label,(nxt,cost,queries))
            i+=1
    assert i==192


def dev_specs():
    for scale in SIZES:
        for i,k in enumerate(NAMES):
            yield k,scale,521183+i


def order(i):
    rng=Random(827319+i)
    plan=[]
    for _ in range(5):
        group=list(ALL)
        rng.shuffle(group)
        plan.extend(group)
    return plan


def dev():
    for i,(k,scale,seed) in enumerate(dev_specs()):
        args=model.load("applications",k).generate(seed,*SIZES[scale])
        yield problem(i,k+"-"+scale,args,order(i))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("group",choices=("validation","stress","dev"))
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    items={"validation":validation, "stress":stress,"dev":dev}[args.group]()
    with args.dest.open("xb") as f:
        for item in items:
            f.write(packed(item)+b"\n")
