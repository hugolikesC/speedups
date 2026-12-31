"""Check sums using coefficient tuples and exact rational arithmetic."""
from fractions import Fraction
from math import comb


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
    if set(total) - {one}:
        raise ArithmeticError("unexpected free variable")
    value=total.get(one,0)
    if value.denominator != 1:
        raise ArithmeticError("expected an integral total")
    return int(value)
