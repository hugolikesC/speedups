"""Verify a tiered sum by monotone searches and polynomial interpolation."""
from math import comb, factorial
from operator import eq, ne, gt, lt, ge, le
from ._rounded_check import oracle as floor_total, POWERS

REL = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}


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
