"""Pin Go development workloads and cross-check the exact Python reference."""
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
Q=HERE.parent/"sum-query"
sys.path.insert(0,str(Q))
import check
import transfer
import confirm
from speedups.sum_query import _parse

ALL=tuple(check.NAMES)
BIG=ALL[:12]
TRY=ALL[12:]


def digest(raw):
    return sha256(raw).hexdigest()


def packed(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")


def workload(folder,code):
    if folder=="control":
        return confirm.control
    if folder!="new":
        return check.load(folder,code)
    path=HERE/folder/code/"workload.py"
    spec=spec_from_file_location("next_"+code,path)
    mod=module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod


def scenario(folder,code,n,seed,tables=None):
    app=workload(folder,code)
    names,edges,expr=_parse(app.SOURCE)
    if folder=="corpus":
        data={k:tables[k.removesuffix("2")] for k in names}
    else:
        data=app.generate(seed,n)
    assert set(names)==set(data)
    result=check.Accelerator(verify=True).sum_query(app.SOURCE,data)
    if folder=="corpus":
        assert app.specialist(data)==result
    elif folder=="applications":
        assert check.load("specialists",code).solve(data)==result
    elif folder=="control":
        assert app.closed(data)==result
    if n and n<=4:
        assert app.direct(data)==result
    return dict(source=app.SOURCE,tables=data,answer=str(result))


def dev_specs():
    for n in (1,4,64,512):
        for i,k in enumerate(ALL):
            yield "applications",k,n,470317+i+17*n
    for k in ALL:
        yield "corpus",k,0,0
    for n in (1,16,64,96):
        yield "control","independent",n,2702+n


def order(i):
    rng=Random(225331+i)
    result=[]
    for _ in range(5):
        group=list(ALL)
        rng.shuffle(group)
        result.extend(group)
    return result


def dev(tables):
    for i,spec in enumerate(dev_specs()):
        problem=scenario(*spec,tables=tables)
        yield dict(id=i,**problem,order=order(i))


def validation():
    for i,(label,source,tables,expected) in enumerate(check.small()):
        yield dict(id=i,source=source,tables=tables,answer=str(expected),order=list(ALL))
    ops=("==","!=","<","<=",">",">=")
    rng=Random(550789)
    for i in range(420):
        n=rng.randint(1,8)
        names=[f"x{k}" for k in range(n)]
        def field(k):
            return f"{names[k]}[{rng.randrange(4)}]"
        def term():
            x=field(rng.randrange(n))
            return str(rng.choice((-1000000,0,1,-2,8192,1000000))) if rng.random()<0.3 else x
        limit=250 if i%4==0 else 4
        extreme=(-1000000,0,0,-1,2,1000000)
        tables={}
        loop=""
        for j in range(n):
            name=f"t{j}"
            m=rng.randint(0 if i%17==0 else 1,limit)
            tables[name]=tuple(tuple(rng.choice(extreme) for _ in range(4)) for _ in range(m))
            loop+=f" for {names[j]} in {name}"
            if j and rng.random()<.78:
                a,b=field(j),field(rng.randrange(j))
                if rng.getrandbits(1):
                    a,b=b,a
                loop+=f" if {a} {rng.choice(ops)} {b}"
        if i%5==0:
            expr=" * ".join(term() for _ in range(29))
        else:
            expr=" * ".join(f"({term()} {rng.choice(('+','-'))} {term()})" for _ in range(rng.randint(1,6)))
        src="sum("+expr+loop+")"
        expected=check.Accelerator(verify=True).sum_query(src,tables)
        yield dict(id=192+i,source=src,tables=tables,answer=str(expected),order=list(ALL))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if len(sys.argv)!=3 or sys.argv[1] not in ("development","validation"):
        raise SystemExit("usage: cases.py development|validation DEST")
    seq=dev(transfer.prepare()) if sys.argv[1]=="development" else validation()
    with Path(sys.argv[2]).open("xb") as out:
        for case in seq:
            out.write(packed(case)+b"\n")
        print("wrote",case["id"]+1,"problems")
