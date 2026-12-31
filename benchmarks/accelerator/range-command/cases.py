"""Generate cross-language checks and development inputs for nested integer loops."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from random import Random
import json
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"range-sums"
sys.path.insert(0,str(BASE))
import model
_spec=spec_from_file_location("installed_range_cases",BASE/"launch.py")
original=module_from_spec(_spec)
_spec.loader.exec_module(original)
NAMES=tuple(model.NAMES)
ALL=NAMES[:12]
SCALES=original.SIZES


def digest(raw):
    return sha256(raw).hexdigest()


def packed(data):
    return json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")


def load(folder,k):
    if k not in NAMES:
        raise ValueError(k)
    path=HERE/folder/k/("stress.py" if folder=="challenges" else "workload.py")
    spec=spec_from_file_location("ranges_"+folder+k,path)
    mod=module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod


def tree(e):
    if type(e) is int:
        return dict(Op="int", Value=e)
    if e[0]=="var":
        return dict(Op="var", Index=e[1])
    return dict(Op=e[0],L=tree(e[1]),R=tree(e[2]))


def problem(i,label,source,params,expected=None,plan=ALL):
    bounds,expr=original.describe(source,params)
    answer=model.oracle(bounds,expr)
    if expected is not None:
        assert type(expected) is int and expected==answer,(label,expected,answer)
    return dict(id=i,label=label,source=source,params=params,bounds=bounds,
                tree=tree(expr),answer=str(answer),order=plan)


def validation():
    rng=Random(4395017)
    for i in range(480):
        d=1+i%5
        names="ijklm"[:d]
        clauses=[]
        for j,name in enumerate(names):
            # A small prefix budget keeps the independent loops tractable.
            stop="n" if not j else str(rng.randrange(3))
            if j and rng.randrange(4):
                stop+="+"+rng.choice(names[:j])
            if j>1 and rng.randrange(5)==0:
                stop+="+"+names[0]
            clauses.append("for "+name+" in range("+stop+")")
        formula="w"
        for _ in range(rng.randrange(1,11-d)):
            formula="("+formula+rng.choice(("+","-","*"))+rng.choice(names)+")"
        source="sum("+formula+" "+" ".join(clauses)+")"
        params={"w":rng.choice((-1000000,-512,-1,0,1,13,1000000)),"n":rng.randrange(5)}
        bounds,expr=original.describe(source,params)
        expected=model.brute(bounds,expr,limit=2000000)
        yield problem(i,"small-"+str(i),source,params,expected)
    for index in range(32):
        power=index%10
        name=" * ".join(["i"]*power) if power else "1"
        source="sum(w * "+name+" for i in range(n))"
        yield problem(480+index,"wide-"+str(index),source,
                      {"n":10**15-index//10,"w":(-1 if index%2 else 1)*1000000})


def stress(partial=False):
    i=0
    for k in NAMES:
        if partial and not (HERE/"challenges"/k/"stress.py").is_file():
            continue
        entries=list(load("challenges",k).cases())
        assert len(entries)==8 and len({r[0] for r in entries})==8
        for label,source,params,expected in entries:
            yield problem(i,k+"-"+label,source,params,expected)
            i+=1
    assert partial or i==192


def order(i):
    rng=Random(521087+i)
    out=[]
    for _ in range(5):
        block=list(ALL)
        rng.shuffle(block)
        out.extend(block)
    return tuple(out)


def dev_specs():
    for scale in SCALES:
        for index,k in enumerate(NAMES):
            yield k,scale,692171+index


def dev():
    for i,(k,scale,seed) in enumerate(dev_specs()):
        app=model.load("loop",k)
        n=original.size(app,seed,scale)
        params=app.generate(seed,n)
        expected=app.specialist(params)
        if scale in ("short","middle"):
            assert app.direct(params)==expected
        yield problem(i,k+"-"+scale,app.SOURCE,params,expected,order(i))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=("dev","validation","stress"))
    p.add_argument("output",type=Path)
    p.add_argument("--partial",action="store_true")
    opts=p.parse_args()
    wave={"dev":dev,"validation":validation,"stress":lambda:stress(opts.partial)}[opts.kind]
    with opts.output.open("xb") as f:
        for item in wave():
            f.write(packed(item)+b"\n")
