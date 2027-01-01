"""Independent point, column and rational crossing controls for the grid study."""
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LATTICE = HERE.parent/"lattice-sums"
sys.path[:0] = [str(HERE),str(HERE.parents[2]),str(LATTICE),str(LATTICE/"quartic")]
from geometry import primitive
from oracle import oracle
from speedups.rounded import _solve as cubic
from speedups._quartic import solve as _quartic


def fourth(n,a,b,d,c):
    return _quartic(n,a,b,d,c,cubic)


def direct(width, height, rules, c):
    """Point enumeration for small, arbitrary inputs."""
    if not width or not height:
        return 0
    assert width*height <= 1000000
    s,a,b,h,k,j,p,q,r,t = c
    result = 0
    for x in range(width):
        for y in range(height):
            if all(u*x+v*y <= w for u,v,w in rules):
                result += s+a*x+b*y+h*x*x+k*x*y+j*y*y+p*x**3+q*x*x*y+r*x*y*y+t*y**3
    return result


def columns(width, height, rules, c):
    """One loop with a direct sum of powers on the other axis."""
    s,a,b,h,k,j,p,q,r,t = c
    result = 0
    for x in range(width):
        lo, hi = 0, height-1
        for u,v,w in rules:
            rem = w-u*x
            if v > 0:
                upper = rem//v
                if upper < hi:
                    hi = upper
            elif v < 0:
                lower = -((-rem)//v)
                if lower > lo:
                    lo = lower
            elif rem < 0:
                hi = -1
                break
        if lo <= hi:
            n = hi-lo+1
            first = (hi+lo)*n//2
            second = (hi*(hi+1)*(2*hi+1)-(lo-1)*lo*(2*lo-1))//6
            third = (hi*(hi+1)//2)**2-((lo-1)*lo//2)**2
            result += ((s+x*(a+x*(h+x*p)))*n + (b+x*(k+x*q))*first
                       + (j+r*x)*second+t*third)
    return result


def active(edges, x, upper):
    a,b,d = edges[0]
    for p,q,r in edges[1:]:
        diff = (p*x+q)*d-(a*x+b)*r
        if (diff < 0 if upper else diff > 0):
            a,b,d = p,q,r
    return a,b,d


def original(width, height, rules, c, total=fourth):
    """Separate every crossing into a single point and the intervals around it."""
    if not width or not height:
        return 0
    top = [(0,height-1,1)]
    bottom = [(0,-1,1)]
    left, stop = 0, width
    for u,v,w in rules:
        if v > 0:
            top.append((-u,w,v))
        elif v < 0:
            bottom.append((u,-w-1,-v))
        elif u > 0:
            stop = min(stop,w//u+1)
        elif u < 0:
            left = max(left,-((-w)//u))
        elif w < 0:
            return 0
    if left >= stop:
        return 0
    cuts = {left,stop}
    for (a,b,d),(p,q,r) in combinations(top+bottom,2):
        den = a*r-p*d
        if den:
            pos = (q*d-b*r)//den
            if left <= pos < stop:
                cuts.update((pos,pos+1))
    f = primitive(c)
    points = sorted(cuts)
    numerator = 0
    for x,end in zip(points,points[1:]):
        a,b,d = active(top,x,True)
        p,q,r = active(bottom,x,False)
        if (a*x+b)*r <= (p*x+q)*d:
            continue
        numerator += total(end,a,b,d,f)-total(end,p,q,r,f)
        if x:
            numerator -= total(x,a,b,d,f)-total(x,p,q,r,f)
    if numerator % 12:
        raise ArithmeticError("fractional grid total")
    return numerator//12


def transpose(width, height, rules, c):
    s,a,b,h,k,j,p,q,r,t = c
    return height,width,tuple((v,u,w) for u,v,w in rules),(s,b,a,j,k,h,t,r,q,p)
