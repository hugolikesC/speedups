"""Check a grid by projecting the constraints, then integrating one edge at a time."""
from ._paired_check import primitive, _quartic
from ._rounded_check import oracle as _cubic


def _clip(lo, hi, a, b):
    """Intersect an inclusive integer range with a*x <= b."""
    if a > 0:
        return lo, min(hi,b//a)
    if a < 0:
        return max(lo,-((-b)//a)), hi
    if b < 0:
        return 1,0
    return lo,hi


def _edge_sum(lines, upper, lo, hi, f):
    result = 0
    for i,(a,b,d) in enumerate(lines):
        start,end = lo,hi
        for j,(p,q,r) in enumerate(lines):
            if i == j:
                continue
            # At a tie give the earlier line priority. Use exact products.
            slope, intercept = a*r-p*d,q*d-b*r
            if not upper:
                slope,intercept = -slope,-intercept
            start,end = _clip(start,end,slope,intercept-(i>j))
            if start > end:
                break
        if start <= end:
            result += _quartic(end+1,a,b,d,f,_cubic)
            if start:
                result -= _quartic(start,a,b,d,f,_cubic)
    return result


def oracle(width, height, rules, coefficients):
    """Each upper edge must be at least as high as every actual lower edge."""
    if not width or not height:
        return 0
    lo, hi = 0, width-1
    top = [(0,height-1,1)]
    bottom = [(0,0,1)]
    for u,v,w in rules:
        if v > 0:
            top.append((-u,w,v))
        elif v < 0:
            bottom.append((u,-w,-v))
        else:
            lo,hi = _clip(lo,hi,u,w)
    # Real feasibility is necessary. At a feasible column containing no
    # integer, floor(upper) == ceil(lower)-1, so its two terms cancel.
    for p,q,r in bottom:
        for a,b,d in top:
            lo,hi = _clip(lo,hi,p*d-a*r,b*r-q*d)
            if lo > hi:
                return 0
    f = primitive(coefficients)
    total = _edge_sum(top,True,lo,hi,f)
    excluded = [(p,q-1,r) for p,q,r in bottom]
    total -= _edge_sum(excluded,False,lo,hi,f)
    if total % 12:
        raise ArithmeticError("fractional grid total")
    return total//12
