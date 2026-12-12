"""Stable exact ordering of integer ratios, without reducing each fraction.

The public operation sorted_ratios accepts an iterable of numerator and
denominator pairs. It returns the original objects in rational order. A
normalized integer prefix is a monotone sort key. Only equal keys require
exact comparisons, which use compare_ratios.
"""
from functools import cmp_to_key
from operator import index, itemgetter

if __package__:
    from .bounded import compare_ratios
    from .ratios import scaled_ratio
else:
    from bounded import compare_ratios
    from ratios import scaled_ratio

__all__ = ["sorted_ratios"]

_DIGITS = 96


def _key(a,b):
    """Exact sign, binary exponent and leading significand of a/b."""
    if not b:
        raise ZeroDivisionError("ratio denominator is zero")
    if not a:
        return (0,0,0)
    sign = 1 if (a<0)==(b<0) else -1
    delta = a.bit_length()-b.bit_length()
    prefix = scaled_ratio(abs(a),abs(b),_DIGITS-delta)
    if prefix >= 1 << _DIGITS:
        prefix >>= 1
    else:
        delta -= 1
    return sign,sign*delta,sign*prefix


def _compare(u,v):
    return compare_ratios(u[1],u[2],v[1],v[2])


def _sort(values,key,reverse):
    tagged = []
    for pair in values:
        a,b = pair
        p,q = index(a),index(b)
        tagged.append((key(p,q),p,q,pair))
    tagged.sort(key=itemgetter(0),reverse=reverse)
    compare = cmp_to_key(_compare)
    start = 0
    while start < len(tagged):
        end = start+1
        while end<len(tagged) and tagged[end][0]==tagged[start][0]:
            end += 1
        if end-start>1:
            tagged[start:end] = sorted(tagged[start:end],key=compare,reverse=reverse)
        start = end
    return [row[3] for row in tagged]


def sorted_ratios(values,*,reverse=False):
    """Return a stable list of (numerator, denominator) pairs in rational order.

    Positive and negative denominators work. A zero denominator raises even
    for a singleton input. No floating-point conversions or GCDs are needed.
    """
    return _sort(values,_key,reverse)


def check():
    from fractions import Fraction
    from random import Random
    rng = Random(93911)
    tests = 0
    for width in (1,63,95,96,97,383,384,385,512,1023,4096):
        base = 1 << width
        items = [(0,1),(0,-2),(1,2),(2,4),(-1,-2),(-3,6),(3,-6)]
        for _ in range(18):
            x = rng.getrandbits(width)
            y = rng.getrandbits(width) or 1
            items.extend([(x,y),(y,-base),(-x,-y),(base+x,base+y)])
        # Inputs either side of a power of two and exact/near ties whose
        # normalized keys agree, even though the actual order can differ.
        for e in (0,width//2,width,width+200):
            items.extend([((base+j)<<e,base) for j in (1,0,-1,2)])
            items.extend([(base,(base+j)<<e) for j in (2,1,0)])
        for reverse in (False,True):
            rng.shuffle(items)
            direct=sorted(items,key=lambda v:Fraction(*v),reverse=reverse)
            result=sorted_ratios(iter(items),reverse=reverse)
            if list(map(id,direct))!=list(map(id,result)):
                raise AssertionError("ratio order or stability mismatch")
            tests+=len(items)
    if sorted_ratios([]):
        raise AssertionError("empty iterable")
    try:
        sorted_ratios([(1,0)])
    except ZeroDivisionError:
        tests += 2
    else:
        raise AssertionError("accepted zero denominator")
    return {"cases":tests}


def _absolute(a,b):
    return (a << _DIGITS)//b


def bench(quick=True):
    """One operation sorts one complete list, including key construction.

    The baseline uses an exact 96-bit fixed-point quotient for each pair,
    followed by the same exact tie repair. No full cross-products are
    required when its absolute keys differ.
    """
    from random import Random
    from statistics import median
    from time import process_time_ns
    rng = Random(7911)
    count=64 if quick else 192
    trials=5 if quick else 9
    rows=[]
    for bits,kind in ((128,"small"),(32768 if quick else 131072,"ordinary"),
                      (4096,"clustered")):
        pairs=[]
        for _ in range(count):
            den=(1 << (bits-1)) | rng.getrandbits(bits-1)
            num=((1 << (bits-1)) | rng.getrandbits(bits-1)) if kind!="clustered" else (
                den + rng.getrandbits(bits-129))
            pairs.append((num,den))
        expected=_sort(pairs,_absolute,False)
        if sorted_ratios(pairs)!=expected:
            raise AssertionError("timed sorts disagree")
        for (a,b),(c,d) in zip(expected,expected[1:]):
            if a*d>c*b:
                raise AssertionError("adjacent ratios out of order")
        times=[[],[]]
        for i in range(trials):
            for j in (i%2,1-i%2):
                key=(_absolute,_key)[j]
                start=process_time_ns()
                result=_sort(pairs,key,False)
                times[j].append(process_time_ns()-start)
                if result!=expected:
                    raise AssertionError("timed sort changed")
        rows.append({"name":f"sort {count} ratios / {kind}","bits":bits,
                     "base_ns":median(times[0]),"fast_ns":median(times[1]),
                     "items":count,"trials":trials})
    return rows
