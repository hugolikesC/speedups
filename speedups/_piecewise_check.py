"""Independent check by bisection and finite differences."""
from math import comb

from .piecewise import _COMPARISONS


def _value(expr, x):
    if type(expr) is int:
        return expr
    if type(expr) is str:
        return x
    op = expr[0]
    if op == "if":
        v = (expr[2] * x + expr[3]) * x + expr[4]
        match = (v < 0, v <= 0, v == 0, v != 0, v >= 0, v > 0)[_COMPARISONS.index(expr[1])]
        return _value(expr[5] if match else expr[6], x)
    a, b = _value(expr[1], x), _value(expr[2], x)
    return a + b if op == "+" else a - b if op == "-" else a * b


def _edges(n, expr):
    """Separate zeros from each sign on both monotone intervals."""
    cuts = {0, n}

    def split(node):
        if type(node) is not tuple:
            return
        if node[0] == "if":
            a, b, c = node[2:5]
            if a < 0 or (not a and b < 0):
                a, b, c = -a, -b, -c
            # The forward difference is 2*a*i+a+b. Find where it changes sign.
            pivot = min(n, max(0, -((a + b) // (2*a)))) if a else 0
            cuts.add(pivot)
            for start, end, sign in ((0, pivot, -1), (pivot, n, 1)):
                for threshold in (0, 1):
                    lo, hi = start, end
                    while lo < hi:
                        m = (lo + hi) // 2
                        if sign * ((a*m + b)*m + c) >= threshold:
                            hi = m
                        else:
                            lo = m + 1
                    cuts.add(lo)
        split(node[-2])
        split(node[-1])

    split(expr)
    return sorted(cuts)


def oracle(n, expr):
    # On each interval every branch is fixed. Summing the binomial basis
    # needs at most nine samples because the polynomial degree is at most eight.
    total = 0
    cuts = _edges(n, expr)
    for lo, hi in zip(cuts, cuts[1:]):
        length = hi - lo
        row = [_value(expr, x) for x in range(lo, min(hi, lo+9))]
        for k in range(1, len(row)+1):
            total += comb(length, k) * row[0]
            row = [b-a for a, b in zip(row, row[1:])]
    return total
