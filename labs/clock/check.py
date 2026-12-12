#!/usr/bin/env python3
"""Deterministic reference checks. Add --native to exercise the C++17 code."""

import argparse
from bisect import bisect_right
from collections import Counter
import json
from math import prod
from random import Random

if __package__:
    from .examples import fixtures,oracle,period
    from .kernel import BASIS,DIMS,PythonClock,block
    from .native import NativeClock
    from .rotation import ordered_products
else:
    from examples import fixtures,oracle,period
    from kernel import BASIS,DIMS,PythonClock,block
    from native import NativeClock
    from rotation import ordered_products


def equal(got,want,label):
    if got!=want:
        raise AssertionError(f"Failed {label}: {got!r} != {want!r}")


def reject(call):
    try:
        call()
    except (ValueError,TypeError):
        return
    raise AssertionError("Invalid input passed validation")


def reference(coeff,state,bits):
    """Interpret each monomial directly, with one final reduction."""
    (e,f,h,d),*rows = coeff
    a,b,v,n,l,m,t = state
    env = dict(A=a,B=b,V=v,N=n)
    def polynomial(row):
        return sum(c*prod(env[x] for x in word) for word,c in zip(BASIS,row))
    p,q,r,u,w,z = map(polynomial,rows)
    out = e*a+f*b,f*a+(e+f)*b,v+h,n+d,l+p,m+q*l+r,t+u*m+w*l+z
    return tuple(x%(1<<bits) for x in out)


def check_engine(clock,rng,reps,counts):
    bits = clock.bits
    ref = PythonClock(bits)
    def row(size):
        return tuple(rng.getrandbits(bits+2)-(1<<bits) for _ in range(size))
    def raw():
        return tuple(row(size) for size in (4,)+DIMS)
    for _ in range(reps):
        left,right,third = raw(),raw(),raw()
        a,b,c = map(clock.compile,(left,right,third))
        x = row(7)
        y = reference(left,x,bits)
        z = reference(right,y,bits)
        equal(clock.apply(a,x),y,'scalar evaluation')
        ab = clock.compose(a,b)
        equal(clock.apply(ab,x),z,'chronological composition')
        equal(clock.batch(iter((a,b)))(x),z,'packed sequence')
        equal(clock.batch(())(x),clock.normalize(x),'empty sequence')
        equal(clock.compose(ab,c),clock.compose(a,clock.compose(b,c)),'association')
        equal(clock.coefficients(ab),ref.compose(ref.compile(left),ref.compile(right)),'all coefficients')
        counts['dense_cases'] += 1
    for sign in (-1,0,1):
        coeff = tuple((sign,)*n for n in (4,)+DIMS)
        g = clock.compile(coeff)
        x = (sign,)*7
        equal(clock.apply(g,x),reference(coeff,x,bits),'limb edge')
        gp = ref.compile(coeff)
        equal(clock.coefficients(clock.compose(g,g)),ref.compose(gp,gp),'coefficient carry')
        counts['carry_cases'] += 1
    for e,f in ((1,0),(0,1),(1,1),(0,0)):
        action = clock.compile(((e,f,-5,7),)+raw()[1:])
        plan = clock.plan(action)
        state = row(7)
        for k in (0,1,9,(1<<(bits+13))+rng.getrandbits(min(bits+8,128))):
            result = plan.apply(state,k)
            equal(result,clock.apply(clock.power(action,k),state),'prepared repetition')
            counts['repeat_cases'] += 1
    if isinstance(clock,NativeClock):
        reject(lambda:clock.apply(b"short",row(7)))
        reject(lambda:clock.compose(clock.identity,b"short"))
        reject(lambda:clock.batch([clock.identity,b"short"]))
        counts['invalid_cases'] += 3


def check_rotations(rng,reps,counts):
    for i in range(reps):
        modulus = rng.randrange(1,503)
        step = rng.choice([0,1,-1,rng.randrange(-2*modulus,2*modulus)])
        cuts = [0]+sorted(rng.sample(range(1,modulus),rng.randrange(min(12,modulus))))
        labels = [chr(65+j) for j in range(len(cuts))]
        queries = [(rng.randrange(-modulus,2*modulus),rng.randrange(240)) for _ in range(7)]
        got = ordered_products(modulus,step,cuts,labels,queries,combine=str.__add__,identity='')
        for (x,k),value in zip(queries,got):
            wanted = ''.join(labels[bisect_right(cuts,(x+j*step)%modulus)-1] for j in range(k))
            equal(value,wanted,'rotation order')
            counts['rotation_queries'] += 1
    # A long sweep where there is a closed-form sum over a full period.
    n = (1<<251)-1
    cycles = (1<<93)+7
    ans = ordered_products(n,1,[0,1,n-7],[2,3,5],[(0,n*cycles)],
                           combine=int.__add__,identity=0)
    equal(ans,[cycles*(2+3*(n-8)+35)],'large quotient')
    counts['rotation_queries'] += 1


def run(native=False,quick=False):
    counts = Counter()
    rng = Random(732297)
    for name,bits,names,state,k,expected in fixtures():
        equal(oracle(names,state,k,bits),expected,name)
        clock = PythonClock(bits)
        equal(clock.plan(period(clock,names)).apply(state,k),expected,name)
        counts['python_fixtures'] += 1
    for bits in ([1,64,65] if quick else [1,7,31,63,64,65,127,128,129,257]):
        check_engine(PythonClock(bits),rng,4 if quick else 16,counts)
        counts['python_widths'] += 1
    if native:
        for bits in ([64] if quick else [1,64,65,127,128,257]):
            clock = NativeClock(bits)
            check_engine(clock,rng,8 if quick else 32,counts)
            for name,width,names,state,k,expected in fixtures():
                if width==bits:
                    equal(clock.plan(period(clock,names)).apply(state,k),expected,name)
                    counts['native_fixtures'] += 1
            counts['native_widths'] += 1
    check_rotations(rng,10 if quick else 100,counts)
    py = PythonClock(32)
    for op in (lambda:PythonClock(0),lambda:block(length={"AB":1}),
               lambda:py.compile(((1,),)),lambda:py.power(py.identity,-1),
               lambda:py.apply(py.identity,[0]),lambda:NativeClock(4097),
               lambda:ordered_products(3,1,[0,0],[1,2],[],combine=int.__add__,identity=0),
               lambda:ordered_products(3,1,[0],[1],[(0,-1)],combine=int.__add__,identity=0)):
        reject(op)
        counts['invalid_cases'] += 1
    return dict(status='pass',**counts)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--native",action="store_true",help="also compile and compare C++ kernels")
    ap.add_argument("--quick",action="store_true",help="short smoke test")
    ap.add_argument("--json",action="store_true")
    args = ap.parse_args()
    report = run(args.native,args.quick)
    if args.json:
        print(json.dumps(report,indent=2))
    else:
        print('PASS',', '.join(f'{v} {k.replace("_"," ")}' for k,v in report.items() if k!='status'))


if __name__=='__main__':
    main()
