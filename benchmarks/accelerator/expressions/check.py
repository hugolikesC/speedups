"""Compare small expressions with enumeration and larger ones with the exact oracle."""
import argparse
from math import prod
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as ref


def random_expr(rng, n, depth):
    if depth<=1 or rng.random()<0.25:
        if rng.randrange(4):
            return ("col",rng.randrange(n),rng.randrange(4))
        return rng.choice((-1000000,-2,-1,0,1,2,1000000))
    a=random_expr(rng,n,depth-1)
    b=a if rng.randrange(8)==0 else random_expr(rng,n,depth-1)
    return (rng.choice(("+","-","*","*")),a,b)


def cases(challenges):
    rng=random.Random(329741)
    count=0
    while count<500:
        n=rng.randrange(1,9)
        expr=random_expr(rng,n,rng.randrange(1,8))
        nodes,depth,terms=ref.shape(expr,n)
        if nodes>95 or depth>32 or terms>64:
            continue
        def row():
            return tuple(rng.choice((-1000000,-7,-2,-1,0,0,1,3,11,1000000)) for _ in range(4))
        tables=tuple(tuple(row() for _ in range(rng.choice((1,1,2,2,3)))) for _ in range(n))
        if count%13==0:
            at=rng.randrange(n)
            tables=tables[:at]+((),)+tables[at+1:]
        edges=tuple((rng.randrange(i),rng.randrange(4),rng.choice(tuple(ref.OPS)),rng.randrange(4)) for i in range(1,n))
        yield f"case-{count}",(tables,edges,rng.randrange(4),expr)
        count+=1
    if challenges:
        for name in ref.NAMES:
            seen=set()
            for label,tables,edges,group,expr in ref.load("challenges",name).cases():
                assert label not in seen and type(label) is str
                seen.add(label)
                assert prod(max(1,len(t)) for t in tables)<=4096
                yield name+"/"+label,(tables,edges,group,expr)
            assert len(seen)==8,name


def verify(challenges, folder, partial):
    def ready(path,name):
        return not partial or (HERE/path/name).is_dir()
    def compare(tag,args,truth):
        for code,f in methods.items():
            try:
                result=f(*args)
                ref.typed(result)
                assert result==truth, (result,truth)
            except Exception as exc:
                raise RuntimeError((tag,code)) from exc
    methods={k:ref.load("python",k).solve for k in ref.NAMES if ready("python",k)}
    successes=0
    for tag,args in cases(challenges):
        ref.validate(*args)
        truth=ref.brute(*args)
        assert ref.oracle(*args)==truth,tag
        compare(tag,args,truth)
        successes+=1
    print(successes,"exact small cases on",len(methods),"methods.",flush=True)
    tables=(((3,2,7,11),)*4096,)*8
    expr=("*",("col",5,0),("-",("col",0,2),("col",0,3)))
    edges=tuple((i//2,0,op,2) for i,op in enumerate(("<","<=","*","!=","<","*","<=")))
    compare("huge",(tables,edges,1,expr),((2,4096**8,-12*4096**8),))
    print("Exact aggregate of 2^96 choices verified.",flush=True)
    for i,k in enumerate(ref.NAMES):
        if not ready(folder,k):
            continue
        app=ref.load(folder,k)
        for size in (1,3,257,8192):
            seed=874271+37*i+size
            args=app.generate(seed,size)
            assert args==app.generate(seed,size),k
            assert ref.validate(*args)<=16
            truth=ref.oracle(*args)
            if size<=3:
                assert ref.brute(*args)==truth,k
            compare((k,size),args,truth)
            assert args==app.generate(seed,size)
        print(k,"all four sizes",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--extra",action="store_true")
    p.add_argument("--partial",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    args=p.parse_args()
    verify(args.extra,args.folder,args.partial)
