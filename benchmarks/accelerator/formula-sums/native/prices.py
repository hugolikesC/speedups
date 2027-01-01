"""Reference sums using integer root neighborhoods and independent short loops."""
from math import isqrt
from operator import lt,le,eq,ne,ge,gt
from pathlib import Path
from random import Random
import runpy
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from expressions import LIMIT,NAMES,SETS,digest

RELATIONS={"<":lt,"<=":le,"==":eq,"!=":ne,">=":ge,">":gt}


def prefix(n,c):
    a,b,d,e=c
    triangle=n*(n-1)//2
    return a*n+b*triangle+d*(2*n-1)*triangle//3+e*triangle**2


def total(n,guard,op,yes,no):
    c,b,a=guard
    roots=[]
    if a:
        delta=b*b-4*a*c
        if delta>=0:
            distance=isqrt(delta)
            roots=[(-b+sign*distance)//(2*a) for sign in (-1,1)]
    elif b:
        roots=[(-c)//b]
    # Replacing a square root by its floor changes either real-valued
    # root by less than one. Isolate every possible integral root.
    cuts={0,n}
    for root in roots:
        cuts.update(x for x in range(root-2,root+4) if 0<x<n)
    points=sorted(cuts)
    compare=RELATIONS[op]
    result=0
    for left,right in zip(points,points[1:]):
        choose=compare(c+left*(b+a*left),0)
        last=right-1
        assert choose==compare(c+last*(b+a*last),0)
        bill=yes if choose else no
        result+=prefix(right,bill)-prefix(left,bill)
    return result


def direct(n,guard,op,yes,no):
    s=0
    for x in range(n):
        val=sum(v*x**j for j,v in enumerate(guard))
        curve=yes if RELATIONS[op](val,0) else no
        s+=sum(v*x**j for j,v in enumerate(curve))
    return s


def boundary():
    for i,name in enumerate(NAMES):
        make=runpy.run_path(str(HERE/"boundaries"/name/"cases.py"))["cases"]
        for seed in (18771+i,671173+i):
            sample=list(make(seed))
            assert sample==list(make(seed)) and 60<=len(sample)<=100,(name,len(sample))
            assert len(set(sample))==len(sample) and {c[2] for c in sample}==RELATIONS.keys(),name
            assert sum(c[0]<=250 for c in sample)>=10 and sum(c[0]>=10**12 for c in sample)>=10,name
            for item in sample:
                yield "check",name,item


def jobs():
    for group,seed in zip(SETS,(1930509,6150798)):
        rng=Random(seed)
        for j in range(96):
            n=(rng.randrange(251),rng.randrange(10**5,2*10**6),rng.randrange(10**9,10**12),
               rng.randrange(10**12,LIMIT+1))[(j//8+j//24)%4]
            m=max(1,min(n,30_000_000))
            x=rng.randrange(m)
            y=rng.randrange(m)
            sign=rng.choice((-1,1))
            root=rng.randrange(max(n,1))
            scale=rng.randint(1,2*LIMIT//max(root,1))
            guard=(
                (rng.choice((-1,0,1)),0,0),
                (-root,1,0),
                (-scale*root,scale,0),
                (x*x,-2*x,1),
                (x*y,-x-y,1),
                (x*y+rng.choice((-1,1)),-x-y,1),
                (rng.randint(-2*LIMIT,2*LIMIT),rng.randint(-2*LIMIT,2*LIMIT),rng.randint(1,2*LIMIT)),
                (-rng.randint(1,2*LIMIT),rng.randint(-10**6,10**6),rng.randint(1,10000)),
            )[j%8]
            op=tuple(RELATIONS)[(j//8+j%8)%6]
            def price(k):
                return tuple(rng.randint(-10**6,10**6) if pos<=k else 0 for pos in range(4))
            yield group,"mix",(n,tuple(sign*t for t in guard),op,price(j//8%4),price((j//8+j)%4))


def rows():
    from itertools import chain
    for i,(group,name,item) in enumerate(chain(boundary(),jobs())):
        n,guard,op,yes,no=item
        assert type(n) is int and 0<=n<=LIMIT and op in RELATIONS
        assert len(guard)==3 and len(yes)==len(no)==4 and yes!=no,(name,i)
        assert all(type(v) is int and abs(v)<=2*LIMIT for v in guard)
        assert all(type(v) is int and abs(v)<=10**6 for v in yes+no)
        value=total(*item)
        if n<=250:
            assert direct(*item)==value,(name,item)
        yield dict(Group=group,Label=f"{name}-{i}",N=n,Guard=guard,Op=op,
                   Yes=yes,No=no,Want=str(value))


if __name__=="__main__":
    from collections import Counter
    data=list(rows())
    print(Counter(r["Group"] for r in data),digest(data))
