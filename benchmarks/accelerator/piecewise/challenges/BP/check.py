"""Check products by splitting at root neighborhoods and summing powers."""

from math import comb, isqrt
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

OPS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def split_at_roots(a, b, c, cuts):
    if a:
        d = b*b - 4*a*c
        if d < 0:
            return
        r = isqrt(d)
        # Replacing the radical by its floor moves each root by less than
        # half a unit. Isolate both neighboring integers and their successors.
        for sign in (-1, 1):
            k = (-b + sign*r) // (2*a)
            cuts.update((k-1, k, k+1, k+2))
    elif b:
        k = (-c) // b
        cuts.update((k, k+1))


def inspect(expr, cuts, tests):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1, 0
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        _, op, a, b, c, left, right = expr
        assert type(op) is str and op in OPS
        assert all(type(x) is int and abs(x) <= 10**30 for x in (a, b, c))
        split_at_roots(a, b, c, cuts)
        tests.add(op)
    else:
        op, left, right = expr
        assert op in ("+", "-", "*")
    nl, hl, dl, tl = inspect(left, cuts, tests)
    nr, hr, dr, tr = inspect(right, cuts, tests)
    degree = dl + dr if expr[0] == "*" else max(dl, dr)
    return nl + nr + 1, 1 + max(hl, hr), degree, tl + tr + (expr[0] == "if")


def coefficients(expr, x):
    if type(expr) is int:
        return [expr]
    if expr == "x":
        return [0, 1]
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        return coefficients(yes if OPS[op](a*x*x + b*x + c, 0) else no, x)
    op, left, right = expr
    p, q = coefficients(left, x), coefficients(right, x)
    if op == "*":
        product = [0] * (len(p) + len(q) - 1)
        for i, a in enumerate(p):
            for j, b in enumerate(q):
                product[i+j] += a*b
        return product
    result = p + [0] * max(0, len(q) - len(p))
    for j, b in enumerate(q):
        result[j] += b if op == "+" else -b
    return result


def interval_sum(p, lo, hi):
    # Telescope (x+1)^k - x^k to recover each next power sum.
    moments = []
    for k in range(1, len(p)+1):
        remaining = hi**k - lo**k - sum(comb(k, i)*v for i, v in enumerate(moments))
        value, remainder = divmod(remaining, k)
        assert not remainder
        moments.append(value)
    return sum(a*b for a, b in zip(p, moments))


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({item[0] for item in data}) == 8
    assert any(n <= 1 for _, n, _, _ in data)
    assert sum(n >= 10**15-24 for _, n, _, _ in data) == 7
    relations = set()
    for label, n, expr, expected in data:
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 20 and type(n) is type(expected) is int and 0 <= n <= 10**15
        assert expr[0] == "*"
        cuts = {0, n}
        nl, hl, dl, tl = inspect(expr[1], cuts, relations)
        nr, hr, dr, tr = inspect(expr[2], cuts, relations)
        assert tl and tr and nl + nr + 1 <= 95 and max(hl, hr) + 1 <= 24 and dl + dr <= 8
        points = sorted(i for i in cuts if 0 <= i <= n)
        result = 0
        for lo, hi in zip(points, points[1:]):
            p = coefficients(expr, lo)
            assert p == coefficients(expr, hi-1)
            result += interval_sum(p, lo, hi)
        assert result == expected, (label, result, expected)
    assert relations == set(OPS)
    print("All eight products match their exact totals and expression limits.")


if __name__ == "__main__":
    main()
