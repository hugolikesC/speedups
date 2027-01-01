"""Independent checks for exact charges with thresholds on x and rounded y."""
from math import comb, factorial
from operator import eq, ne, gt, lt, ge, le
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from speedups._rounded_check import oracle as floor_total, POWERS

REL = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
LIMIT = 10**15


def validate(n, a, b, d, expr):
    """Check the published domain, including every inactive branch."""
    assert all(type(v) is int for v in (n, a, b, d))
    assert 0 <= n <= LIMIT and max(abs(a), abs(b)) <= LIMIT and 1 <= d <= LIMIT
    count = 0

    def visit(t, height):
        nonlocal count
        count += 1
        assert count <= 79 and height <= 18
        if type(t) is int:
            assert abs(t) <= 10000
            return 0
        if type(t) is str:
            assert t in ("x", "y")
            return 1
        assert type(t) is tuple and t and type(t[0]) is str
        if t[0] == "if":
            assert len(t) == 8 and type(t[1]) is str and t[1] in ("x", "y")
            assert type(t[2]) is str and t[2] in REL
            assert all(type(v) is int and abs(v) <= 10**30 for v in t[3:6])
        else:
            assert t[0] in ("+", "-", "*") and len(t) == 3
        p, q = visit(t[-2], height+1), visit(t[-1], height+1)
        deg = p+q if t[0] == "*" else max(p, q)
        assert deg <= 3
        return deg
    visit(expr, 1)
    return count


def value(t, x, y, u, v):
    """Take branches at (x,y). Evaluate their chosen polynomials at (u,v)."""
    if type(t) is int:
        return t
    if type(t) is str:
        return u if t == "x" else v
    op = t[0]
    if op == "if":
        _, var, relation, p, q, r, yes, no = t
        z = x if var == "x" else y
        child = yes if REL[relation](p*z*z+q*z+r, 0) else no
        return value(child, x, y, u, v)
    left, right = value(t[1], x, y, u, v), value(t[2], x, y, u, v)
    return left+right if op == "+" else left-right if op == "-" else left*right


def loop(n, a, b, d, expr):
    assert n <= 10000
    return sum(value(expr, x, y, x, y) for x in range(n) for y in [(a*x+b)//d])


def first_true(lo, hi, test):
    while lo < hi:
        mid = (lo+hi)//2
        if test(mid):
            hi = mid
        else:
            lo = mid+1
    return lo


def boundaries(n, a, b, d, tree):
    """Split each quadratic at its vertex, then search each monotone half.

    Search on x itself. This works even when a whole range of y is skipped
    or a thousand positions share a single value of y.
    """
    edges = {0, n}

    def visit(t):
        if type(t) is not tuple:
            return
        if t[0] == "if":
            _, var, _, p, q, r, _, _ = t

            def arg(x):
                return x if var == "x" else (a*x+b)//d

            def poly(x):
                z = arg(x)
                return p*z*z+q*z+r

            stop = n
            if p:
                split = (-q)//(2*p)
                if var == "x" or a >= 0:
                    stop = first_true(0, n, lambda x: arg(x) > split)
                else:
                    stop = first_true(0, n, lambda x: arg(x) <= split)
                edges.add(stop)
            for lo, hi in ((0, stop), (stop, n)):
                if lo >= hi:
                    continue
                sign = 1 if poly(lo) <= poly(hi-1) else -1
                edges.add(first_true(lo, hi, lambda x: sign*poly(x) >= 0))
                edges.add(first_true(lo, hi, lambda x: sign*poly(x) > 0))
        visit(t[-2])
        visit(t[-1])

    visit(tree)
    return sorted(edges)


# Numerators of binomial polynomials for orders zero through three.
FALL = ((1,), (0, 1), (0, -1, 1), (0, 2, -3, 1))


def polynomial(t, x, y):
    """Interpolate the chosen polynomial on a triangular grid of ten points."""
    grid = {(i, j): value(t, x, y, i, j) for i, j in POWERS}
    coeffs = dict.fromkeys(POWERS, 0)
    for i, j in POWERS:
        diff = sum((-1)**(i+j-u-v)*comb(i,u)*comb(j,v)*grid[u,v]
                   for u in range(i+1) for v in range(j+1))
        scale = factorial(i)*factorial(j)
        assert diff % scale == 0
        if diff:
            for u, left in enumerate(FALL[i]):
                for v, right in enumerate(FALL[j]):
                    coeffs[u,v] += left*right*(diff//scale)
    return tuple(coeffs.values())


def oracle(n, a, b, d, expr):
    total = 0
    edges = boundaries(n, a, b, d, expr)
    for lo, hi in zip(edges, edges[1:]):
        weights = polynomial(expr, lo, (a*lo+b)//d)
        total += floor_total(hi, a, b, d, weights)-floor_total(lo, a, b, d, weights)
    return total
