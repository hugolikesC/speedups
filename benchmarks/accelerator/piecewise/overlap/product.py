"""Exact totals for a product of two constant-rate conditional expressions."""
from math import isqrt


def band(n, node):
    """Represent a rate as a base plus a change on [lo,hi) and possibly one later point."""
    _, test, a, b, c, yes, no = node
    if test == "==" or test == "!=":
        if test == "!=":
            yes, no = no, yes
        if a == 0:
            if b == 0:
                return (yes if c == 0 else no), 0, 0, 0, None
            x, rem = divmod(-c, b)
            if rem or x < 0 or x >= n:
                return no, 0, 0, 0, None
            return no, yes - no, x, x + 1, None
        delta = b * b - 4 * a * c
        if delta < 0:
            return no, 0, 0, 0, None
        root = isqrt(delta)
        if root * root != delta:
            return no, 0, 0, 0, None
        if a < 0:
            root = -root
        x, rem = divmod(-b - root, 2 * a)
        y, rem2 = divmod(-b + root, 2 * a)
        if rem or x < 0 or x >= n:
            if rem2 or y < 0 or y >= n:
                return no, 0, 0, 0, None
            return no, yes - no, y, y + 1, None
        other = y if not rem2 and x < y < n else None
        return no, yes - no, x, x + 1, other

    # Shift strict bounds before taking the integer complement. Orient the
    # condition so the exceptional region is an interval or a prefix.
    if test[0] == ">":
        a, b, c = -a, -b, -c
    if len(test) == 1:
        c += 1
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, 1 - c
        yes, no = no, yes
    if a:
        delta = b * b - 4 * a * c
        if delta < 0:
            return no, 0, 0, 0, None
        root = isqrt(delta)
        lo = -((root + b) // (2 * a))
        hi = (root - b) // (2 * a) + 1
        if lo < 0:
            lo = 0
    elif b:
        lo = 0
        hi = (-c) // b + 1
    else:
        return (yes if c <= 0 else no), 0, 0, 0, None
    if hi > n:
        hi = n
    if hi <= lo:
        return no, 0, 0, 0, None
    if lo == 0 and hi == n:
        return yes, 0, 0, 0, None
    return no, yes - no, lo, hi, None


def total(n, expr):
    """Require a validated product of two flat rates with constant branches."""
    base, delta, lo, hi, extra = band(n, expr[1])
    other, change, first, end, point = band(n, expr[2])
    # Expand (base + delta I) * (other + change J). The only cross-term
    # uses the cardinality of the intersection of the exceptional sets.
    overlap = (hi if hi < end else end) - (lo if lo > first else first)
    if overlap < 0:
        overlap = 0
    if extra is not None:
        overlap += first <= extra < end or extra == point
    if point is not None:
        overlap += lo <= point < hi
    left = hi - lo + (extra is not None)
    right = end - first + (point is not None)
    return (base * n + delta * left) * other + (base * right + delta * overlap) * change


def eligible(expr):
    return (type(expr) is tuple and expr[0] == "*"
            and type(expr[1]) is tuple and expr[1][0] == "if"
            and type(expr[2]) is tuple and expr[2][0] == "if"
            and type(expr[1][5]) is int and type(expr[1][6]) is int
            and type(expr[2][5]) is int and type(expr[2][6]) is int)
