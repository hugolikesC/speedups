#!/usr/bin/env python3
"""Check candidate coverage, prefix discrepancies, bounds and exact answers."""
from itertools import product
from random import Random
from sys import maxsize

from covered import Plan, contains, has_inversion, intersects

if not __debug__:
    raise RuntimeError("run with assertions enabled")


def visit(plan,n,target):
    calls = []
    def probe(side,i,j):
        calls.append((side,i,j))
        return i <= target < j
    ok = plan(n,lambda i,j:probe(0,i,j),lambda i,j:probe(1,i,j))
    assert ok is (0 <= target < n)
    return calls


def verify(plan,n):
    a,b = plan.weights
    total = a+b
    whole = visit(plan,n,-1)
    lo = used = front = 0
    hi = n
    for t,(side,i,j) in enumerate(whole,1):
        width = min(plan.limit,plan.first << ((t-1)//2),hi-lo)
        assert 0 <= i < j <= n and j-i==width
        if side==0:
            assert i==lo
            lo = j
            used += width
            front += 1
        else:
            assert j==hi
            hi = i
        assert front == (t*a+total//2)//total
        assert 2*abs(total*front-a*t) <= total
        assert abs(total*used-a*(n-hi+lo)) < total*plan.limit
    assert lo==hi
    assert len(whole) <= (n+plan.first-1)//plan.first
    for pos in range(n):
        calls = visit(plan,n,pos)
        assert calls==whole[:len(calls)] and calls[-1][1]<=pos<calls[-1][2]
        for weight,weights in ((a,(1,0)),(b,(0,1))):
            if weight:
                one_end = Plan(plan.first,plan.limit,weights)
                k = len(visit(one_end,n,pos))
                assert len(calls) <= (k*total+weight-1)//weight


def coverage():
    settings = [(1,1),(1,3),(2,7),(4,4),(5,6),(7,32)]
    weights = [(0,1),(1,0),(1,1),(1,2),(2,1),(7,18),(71,3),(maxsize,1)]
    tests = 0
    for size,ratio in product(settings,weights):
        schedule = Plan(*size,ratio)
        for n in range(35):
            verify(schedule,n)
            tests += 1
    print("PASS",tests,"schedule and length combinations with every singleton hit and a miss")


def examples():
    plans = [Plan(1,1),Plan(2,11,(3,1)),Plan(3,5,(2,7)),Plan(5,29,(0,1)),Plan(4,13)]
    tokens = [bytes(x) for n in range(5) for x in product((0,255),repeat=n)]
    for n in range(9):
        for x in product((0,255),repeat=n):
            data = bytes(x)
            for token in tokens:
                expected = token in data
                for plan in plans:
                    assert contains(data,token,plan) is expected
    rng = Random(91047)
    for _ in range(300):
        n = rng.randrange(500)
        width = rng.randrange(1,80)
        marker = rng.randbytes(width)
        cut = rng.randrange(n+1)
        data = rng.randbytes(cut)+marker+rng.randbytes(n-cut)
        values = sorted(rng.randrange(3000) for _ in range(n))
        if n and rng.randrange(2):
            values[rng.randrange(n)] = -1
        wanted = frozenset(rng.randrange(5000) for _ in range(rng.randrange(25)))
        inversion = any(x>y for x,y in zip(values,values[1:]))
        match = bool(set(values) & wanted)
        for plan in plans:
            assert contains(data,marker,plan) is True
            assert has_inversion(values,plan) is inversion
            assert has_inversion(tuple(values),plan) is inversion
            assert intersects(values,wanted,plan) is match
            assert intersects(tuple(values),wanted,plan) is match
    for i in range(-12,13):
        token = b"error-count=1"
        data = b"0"*(32768+i)+token+b"0"*(32768-i)
        assert contains(data,token)
    print("PASS exhaustive binary tokens, overlap boundaries, long tokens, ordering and set overlap")


def invalid():
    bad = [(0,1),(2,1),(True,8),(1,maxsize+1),(2,2,(0,0)),(1,1,(-1,2)),(1,2,(1,1.0))]
    for args in bad:
        try:
            Plan(*args)
        except ValueError:
            continue
        raise AssertionError("accepted bad plan")
    for n in (-1,True,maxsize+1):
        try:
            Plan(1,1)(n,lambda a,b:False)
        except ValueError:
            continue
        raise AssertionError("accepted bad length")
    def fail(a,b):
        raise ArithmeticError
    try:
        Plan(1,1)(3,fail)
    except ArithmeticError:
        pass
    else:
        raise AssertionError("callback error was swallowed")
    print("PASS invalid arguments and callback exceptions")


if __name__=="__main__":
    coverage()
    examples()
    invalid()
