"""Exact controls for nested integer loops with nonnegative affine stops."""
from fractions import Fraction
from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]


def load(folder,name):
    file={"python":"candidate","applications":"workload","new":"workload",
          "challenges":"stress","specialists":"specialist","loop":"workload"}[folder]
    if name not in NAMES:
        raise ValueError(name)
    spec=spec_from_file_location(folder+"_"+name,HERE/folder/name/(file+".py"))
    m=module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


def validate(bounds,expr):
    assert type(bounds) is tuple and 1<=len(bounds)<=5
    for i,row in enumerate(bounds):
        assert type(row) is tuple and len(row)==i+1
        assert all(type(v) is int and 0<=v<=(8 if j else 10**15) for j,v in enumerate(row))
    nodes=0
    def walk(e,level):
        nonlocal nodes
        nodes+=1
        assert level<=24 and nodes<=63
        if type(e) is int:
            assert abs(e)<=1000000
            return 0
        assert type(e) is tuple and type(e[0]) is str
        if e[0]=="var":
            assert len(e)==2 and type(e[1]) is int and 0<=e[1]<len(bounds)
            return 1
        assert len(e)==3 and e[0] in ("+","-","*")
        a,b=walk(e[1],level+1),walk(e[2],level+1)
        return a+b if e[0]=="*" else max(a,b)
    k=walk(expr,1)+len(bounds)
    assert k<=10
    return k


def brute(bounds,expr,limit=100000):
    """Bound prefix visits as well as final selections."""
    prefix=[]
    remaining=limit
    def val(e):
        if type(e) is int:
            return e
        if e[0]=="var":
            return prefix[e[1]]
        a,b=val(e[1]),val(e[2])
        return a+b if e[0]=="+" else a-b if e[0]=="-" else a*b
    def loop(i):
        nonlocal remaining
        if i==len(bounds):
            return val(expr)
        row=bounds[i]
        stop=row[0]+sum(a*x for a,x in zip(row[1:],prefix))
        remaining-=stop
        if remaining<0:
            raise ValueError("brute-force visit limit")
        total=0
        for x in range(stop):
            prefix.append(x)
            total+=loop(i+1)
            prefix.pop()
        return total
    return loop(0)


def plus(a,b,weight=1):
    out=a.copy()
    for k,v in b.items():
        value=out.get(k,0)+weight*v
        if value:
            out[k]=value
        else:
            out.pop(k,None)
    return out


def times(a,b):
    result={}
    for i,x in a.items():
        for j,y in b.items():
            key=tuple(r+s for r,s in zip(i,j))
            result[key]=result.get(key,0)+x*y
    return {k:v for k,v in result.items() if v}


def oracle(bounds,expr):
    """Eliminate the last coordinate by telescoping powers. Keep exact fractions."""
    d=len(bounds)
    one=(0,)*d
    def unit(j):
        return tuple(int(i==j) for i in range(d))
    def polynomial(e):
        if type(e) is int:
            return {one:e} if e else {}
        if e[0]=="var":
            return {unit(e[1]):1}
        a,b=polynomial(e[1]),polynomial(e[2])
        return times(a,b) if e[0]=="*" else plus(a,b,1 if e[0]=="+" else -1)
    total=polynomial(expr)
    for pos in reversed(range(d)):
        if not total:
            return 0
        row=bounds[pos]
        stop={one:row[0]} if row[0] else {}
        stop.update({unit(j):x for j,x in enumerate(row[1:]) if x})
        power={one:1}
        sums=[]
        for k in range(1+max(ex[pos] for ex in total)):
            power=times(power,stop)
            current=power
            for j,earlier in enumerate(sums):
                current=plus(current,earlier,-comb(k+1,j))
            sums.append({key:Fraction(x,k+1) for key,x in current.items()})
        result={}
        for ex,x in total.items():
            key=ex[:pos]+(0,)+ex[pos+1:]
            result=plus(result,times({key:x},sums[ex[pos]]))
        total=result
    assert set(total)<={one}
    value=total.get(one,0)
    assert value.denominator==1
    return int(value)


def interpolate(bounds,expr):
    """Independent control when constant stops share one large size.

    Keep the formula fixed. Replace all free bounds equal to the first
    bound with one parameter and reconstruct the resulting polynomial.
    All other stops must be small on the sampling grid.
    """
    degree=validate(bounds,expr)
    n=bounds[0][0]
    values=[]
    for u in range(degree+1):
        sample=tuple((u,*row[1:]) if row[0]==n and not any(row[1:]) else row for row in bounds)
        values.append(brute(sample,expr))
    total=0
    for k in range(degree+1):
        total+=values[0]*comb(n,k)
        values=[b-a for a,b in zip(values,values[1:])]
    return total
