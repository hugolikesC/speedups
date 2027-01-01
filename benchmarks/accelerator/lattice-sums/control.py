"""Independent direct, alternating and bounded-period controls for paired floors."""
from math import comb, gcd, lcm
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE/"quartic"), str(HERE.parents[2])]
from geometry import primitive, solve, RELATIONS
from oracle import oracle, value, differences, POWERS
from speedups.rounded import _solve as cubic

LIMIT = 10**15
ZERO = (0,)*10


def reference_fourth(n, a, b, d, c, lower):
    return oracle(n, a, b, d, c)


def direct(n, left, relation, right, yes, no):
    a,b,d = left
    p,q,r = right
    assert n <= 2000
    total = 0
    for x in range(n):
        y, z = (a*x+b)//d, (p*x+q)//r
        total += value(x,y,yes if RELATIONS[relation](y,z) else no)
    return total


def periodic(n, left, relation, right, yes, no):
    """Each residue class turns both floors into ordinary linear functions."""
    a, b, d = left
    p, q, r = right
    period = lcm(d//gcd(a,d), r//gcd(p,r))
    if period > 1024:
        raise ValueError("period is too long for the test control")
    slope = a*period//d - p*period//r
    result = 0
    for start in range(min(n,period)):
        length = (n-1-start)//period+1
        diff = (a*start+b)//d - (p*start+q)//r
        points = {0, length}
        if slope:
            cross = (-diff)//slope
            points.update(t for t in (cross,cross+1) if 0 < t < length)
        points = sorted(points)
        for lo, hi in zip(points, points[1:]):
            used = yes if RELATIONS[relation](diff+slope*lo,0) else no
            ys = []
            for k in range(lo,lo+4):
                x = start+k*period
                ys.append(value(x, (a*x+b)//d, used))
            result += sum(c*comb(hi-lo,i+1) for i,c in enumerate(differences(ys)))
    return result


def inputs():
    rng = Random(53814)
    def coeffs():
        return tuple(rng.randint(-10**6, 10**6) for _ in range(10))
    def line():
        return (rng.randint(-70,70), rng.randint(-40,40), rng.randint(1,18))
    for i in range(3600):
        n = rng.randrange(120)
        a,b,d = left = line()
        right = line()
        if i%2 == 0:
            right = a, b+rng.choice((-d-1,-d,-d+1,-1,0,1,d-1,d,d+1)), d
        rel = rng.choice(tuple(RELATIONS))
        job = n, left, rel, right, coeffs(), coeffs()
        answer = direct(*job)
        if i%7 == 0:
            assert answer == periodic(*job)
        yield "small", job, answer
    for i in range(252):
        n = rng.choice((LIMIT, LIMIT-1, 10**12+11))
        a,b,d = line()
        p,q,r = line()
        if i%3 == 0:
            p,q,r = a,b+1,d
        elif i%3 == 1:
            b = rng.choice((n,-n,n//2,-n//2))
            q = rng.choice((n-1,1-n,0))
        job = n, (a,b,d), tuple(RELATIONS)[i%6], (p,q,r), coeffs(), coeffs()
        yield "period", job, periodic(*job)
    # Compare two schedules whose relative phase flips at every position.
    for n in (1, 2, 3, 10**12+17, LIMIT-1, LIMIT):
        m = (n+1)//2
        for sign in (1,-1):
            left, right = (sign,0,2), (sign,-1,2)
            for j, (p,q) in enumerate(POWERS[:10]):
                c = tuple(int(k == j) for k in range(10))
                powers = (m, m*(m-1)//2, m*(m-1)*(2*m-1)//6, (m*(m-1)//2)**2)
                yield "alternating", (n, left, ">", right, c, ZERO), (2**p)*(sign**q)*powers[p+q]
    for i in range(48):
        n = rng.choice((0, 1, 8, LIMIT-1, LIMIT))
        a, b, d = (rng.choice((-1,1))*rng.randrange(1,LIMIT), -1, 478544560574293)
        left = (a,b,d)
        right = (a,b-d,d)
        relation = tuple(RELATIONS)[i%6]
        yes, no = coeffs(), coeffs()
        active = yes if RELATIONS[relation](0,-1) else no
        yield "separated", (n,left,relation,right,yes,no), cubic(n,*left,active)


def check(fourth=reference_fourth):
    if not __debug__:
        raise RuntimeError("enable assertions")
    rng = Random(51911)
    for _ in range(2000):
        x,y = rng.randint(-70,70), rng.randint(-40,40)
        c = tuple(rng.randint(-10**6,10**6) for _ in range(10))
        f = primitive(c)
        assert value(x,y,f)-value(x,y-1,f) == 12*value(x,y,c)
    counts = {}
    for group, job, want in inputs():
        result = solve(*job, cubic, fourth)
        assert type(result) is int and result == want, (group,job,result,want)
        counts[group] = counts.get(group,0)+1
    return counts


if __name__ == "__main__":
    print(check())
