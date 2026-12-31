"""Independent checks by monotone search and interpolation."""

import operator
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


REL = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(e, guards):
    """Return syntactic degree, depth and size, counting repeated subtrees."""
    if type(e) is int:
        assert abs(e) <= 10**6
        return 0, 1, 1
    if type(e) is str:
        assert e == "x"
        return 1, 1, 1
    assert type(e) is tuple and e and type(e[0]) is str
    if e[0] == "if":
        op, rel, a, b, c, left, right = e
        assert type(rel) is str and rel in REL
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert a != 0 and b == 0 and a*c < 0
        guards.append((rel, a, c))
    else:
        op, left, right = e
        assert op in ARITH
    d, h, s = shape(left, guards)
    f, j, t = shape(right, guards)
    return (d + f if op == "*" else max(d, f)), max(h, j) + 1, s + t + 1


def point(e, x):
    if type(e) is int:
        return e
    if e == "x":
        return x
    if e[0] == "if":
        _, rel, a, b, c, yes, no = e
        return point(yes if REL[rel](a*x*x + b*x + c, 0) else no, x)
    return ARITH[e[0]](point(e[1], x), point(e[2], x))


def control(n, expr, guards, degree):
    if n <= 32:
        return sum(point(expr, x) for x in range(n))
    cuts = {0, n}
    for _, a, c in guards:
        if a < 0:
            a, c = -a, -c
        # Normalized quadratics increase on nonnegative integers. Find
        # the first nonnegative and the first strictly positive value.
        for target in (0, 1):
            lo, hi = 0, n
            while lo < hi:
                mid = (lo + hi) // 2
                if a*mid*mid + c < target:
                    lo = mid + 1
                else:
                    hi = mid
            cuts.add(lo)

    edges = sorted(cuts)
    total = 0
    for start, end in zip(edges, edges[1:]):
        width = end - start
        values = [point(expr, start + i) for i in range(min(width, degree + 1))]
        # Summing the kth Newton basis term gives C(width, k+1).
        for k in range(len(values)):
            total += comb(width, k + 1) * values[0]
            values = [v - u for u, v in zip(values, values[1:])]
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels, relations = set(), set()
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label, n, expr, expected = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 12 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        guards = []
        degree, depth, size = shape(expr, guards)
        assert degree <= 8 and depth <= 24 and size <= 95 and guards
        relations.update(rel for rel, _, _ in guards)
        actual = control(n, expr, guards, degree)
        assert actual == expected, (label, actual, expected)
    assert relations == REL.keys()
    print("All eight cases passed the contract and independent total checks.")


if __name__ == "__main__":
    main()
