"""Exact boundaries and finite differences for piecewise polynomial totals."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from math import comb
import sys

HERE=Path(__file__).resolve().parent
NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]


def load(folder,name):
    files={"python":"candidate","applications":"workload","new":"workload",
           "challenges":"stress","specialists":"specialist"}
    if name not in NAMES:
        raise ValueError(name)
    path=HERE/folder/name/(files[folder]+".py")
    spec=spec_from_file_location(folder+"_"+name,path)
    m=module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


OPS=("<","<=","==","!=",">=",">")


def validate(n,expr):
    assert type(n) is int and 0<=n<=10**15
    count=0
    def visit(e,level):
        nonlocal count
        count+=1
        assert level<=24 and count<=95
        if type(e) is int:
            assert abs(e)<=10**6
            return 0
        if type(e) is str:
            assert e=="x"
            return 1
        assert type(e) is tuple and type(e[0]) is str
        if e[0]=="if":
            assert len(e)==7 and type(e[1]) is str and e[1] in OPS
            assert all(type(v) is int and abs(v)<=10**30 for v in e[2:5])
            return max(visit(e[5],level+1),visit(e[6],level+1))
        assert len(e)==3 and e[0] in ("+","-","*")
        a=visit(e[1],level+1)
        b=visit(e[2],level+1)
        return a+b if e[0]=="*" else max(a,b)
    degree=visit(expr,1)
    assert degree<=8
    return count,degree


def value(e,x):
    if type(e) is int:
        return e
    if type(e) is str:
        return x
    op=e[0]
    if op=="if":
        v=(e[2]*x+e[3])*x+e[4]
        test=(v<0,v<=0,v==0,v!=0,v>=0,v>0)[OPS.index(e[1])]
        return value(e[5] if test else e[6],x)
    a,b=value(e[1],x),value(e[2],x)
    return a+b if op=="+" else a-b if op=="-" else a*b


def edges(n,expr):
    """Split at changes of sign, keeping zeros separate from both signs."""
    cuts={0,n}
    def split(e):
        if type(e) is not tuple:
            return
        if e[0]=="if":
            a,b,c=e[2:5]
            if a<0 or (not a and b<0):
                a,b,c=-a,-b,-c
            # For a positive parabola, the forward difference changes sign
            # at the first integer i with 2*a*i+a+b >= 0.
            pivot=min(n,max(0,-((a+b)//(2*a)))) if a else 0
            cuts.add(pivot)
            for start,end,sign in ((0,pivot,-1),(pivot,n,1)):
                # On this interval, sign*f is nondecreasing and integral.
                for threshold in (0,1):
                    lo,hi=start,end
                    while lo<hi:
                        m=(lo+hi)//2
                        if sign*((a*m+b)*m+c)>=threshold:
                            hi=m
                        else:
                            lo=m+1
                    cuts.add(lo)
        split(e[-2])
        split(e[-1])
    split(expr)
    return sorted(cuts)


def oracle(n,expr):
    # On each interval all predicates are constant, and the selected
    # expression is a polynomial of degree at most eight. The sum of
    # binomial(x,j) over x=0..length-1 is binomial(length,j+1).
    total=0
    cuts=edges(n,expr)
    for lo,hi in zip(cuts,cuts[1:]):
        length=hi-lo
        row=[value(expr,x) for x in range(lo,min(hi,lo+9))]
        for k in range(1,len(row)+1):
            total+=comb(length,k)*row[0]
            row=[b-a for a,b in zip(row,row[1:])]
    return total
