"""Reproducible single-line sums with wide offsets, weights and exact answers."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parents[1])]
from geometry import primitive
from oracle import oracle, value, progression

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SHAPES = ("small divisors","dense","one term","long chain","flat","primitive")
GROUPS = ("initial","transfer")
SIZES = (8,200000,10**9,10**15)
LIMIT = 10**15


def validate(n,a,b,d,c):
    assert 0 <= n <= LIMIT and abs(a)<=LIMIT and abs(b)<=10**32 and 1<=d<=LIMIT
    assert len(c)==15 and all(type(x) is int and abs(x)<=10**60 for x in c)


def direct(n,a,b,d,c):
    assert 0<=n<=512
    return sum(value(x,(a*x+b)//d,c) for x in range(n))


def weights(rng,bound):
    return tuple(rng.randint(-bound,bound) for _ in range(15))


def cases():
    rng = Random(849307)
    for k in range(15):
        c = tuple(int(i==k) for i in range(15))
        for n,a,b,d in ((0,0,0,1),(1,-1,-1,3),(17,-6,-100,29),
                        (61,LIMIT,10**32,LIMIT-1),(29,-LIMIT,-10**32,1)):
            args = n,a,b,d,c
            yield "basis",args,direct(*args)
    for i in range(512):
        n = rng.randrange(140)
        d = rng.choice((1,7,31,LIMIT,rng.randint(1,LIMIT)))
        a = rng.choice((0,1,-1,d,-d,d-1,1-d,rng.randint(-LIMIT,LIMIT)))
        b = rng.choice((0,1,-1,d,d-1,-10**32,10**32,rng.randint(-10**32,10**32)))
        c = weights(rng,10**60 if i%7==0 else 10**6)
        if i%6 == 0:
            c = (*c[:10],0,0,0,0,0)
        if i%31 == 0:
            c = (0,)*15
        args = n,a,b,d,c
        want = direct(*args)
        if not i%11:
            assert want == oracle(*args)
        yield "short",args,want
    for i in range(96):
        n,a = rng.choice((LIMIT,LIMIT-1,10**12+7)),rng.randint(-LIMIT,LIMIT)
        b,d = rng.randint(-10**32,10**32),rng.randrange(1,139)
        c = weights(rng,10**60 if not i%3 else 10**6)
        args = n,a,b,d,c
        want = progression(*args)
        assert want == oracle(*args)
        yield "period",args,want
    for i in range(48):
        n,a,d = LIMIT-i,rng.randint(-LIMIT,LIMIT),rng.randrange(1,LIMIT)
        b = rng.randint(-10**32,10**32)
        c = weights(rng,10**60 if not i%2 else 10**6)
        tail = a,b,d,c
        full = oracle(n,*tail)
        prev = oracle(n-1,*tail)
        assert full-prev == value(n-1,(a*(n-1)+b)//d,c)
        yield "last",(n,*tail),full
        yield "last",(n-1,*tail),prev


def jobs():
    pair = [1,1]
    while sum(pair[-2:]) <= LIMIT:
        pair.append(sum(pair[-2:]))
    for group,seed in zip(GROUPS,(3120111,9033605)):
        rng = Random(seed)
        for shape in SHAPES:
            for j in range(16):
                n = SIZES[j%4]
                bound = (10**6,10**24,10**45,10**60)[j//4]
                a = rng.randint(-LIMIT,LIMIT)
                offset = 10**32 if j>=8 else LIMIT
                b = rng.randint(-offset,offset)
                d = rng.randrange(1,LIMIT+1)
                c = weights(rng,bound)
                if shape=="small divisors":
                    d = rng.randrange(1,129)
                    a = rng.randint(-240,240)
                if shape=="one term":
                    term = 10+rng.randrange(5)
                    c = tuple(v if i==term else 0 for i,v in enumerate(c))
                if shape=="long chain":
                    k = rng.randrange(50,len(pair))
                    a,d = pair[k-1]*rng.choice((-1,1)),pair[k]
                if shape=="flat":
                    a = rng.choice((-2,-1,0,1,2))
                    d = rng.choice((10**12,10**14,LIMIT))
                    b = rng.choice((-d-1,-1,0,1,d-1))
                if shape=="primitive":
                    c = primitive(tuple(v//100 for v in c[:10]))
                    d = rng.choice((17,491,10007,rng.randrange(2,10**10)))
                    a = rng.randint(-d,d)
                args = n,a,b,d,c
                validate(*args)
                want = oracle(*args)
                if n==8:
                    assert want==direct(*args)
                elif d<=256:
                    assert want==progression(*args)
                stamp = sha256(json.dumps(args,separators=(",",":")).encode("ascii")).hexdigest()
                yield [group,shape,j,n,stamp,str(want)],args,want


def request(label,args,want,order=()):
    validate(*args)
    n,a,b,d,c = args
    return dict(Label=label,N=n,A=a,B=str(b),D=d,C=list(map(str,c)),Want=str(want),Order=order)
