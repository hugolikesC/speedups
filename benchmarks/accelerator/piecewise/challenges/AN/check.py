"""Check signed-domain clipping with exact polynomial pieces."""

from itertools import zip_longest
from math import comb, isqrt
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dimensions(node, guards):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        guards.append((a, b, c))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    p, h, s = dimensions(left, guards)
    q, k, t = dimensions(right, guards)
    return (p + q if node[0] == "*" else max(p, q)), 1 + max(h, k), 1 + s + t


def root_buckets(a, b, c):
    # Replacing the square root by its integer floor moves either real
    # root by less than one unit, even with a negative denominator.
    if a:
        discriminant = b * b - 4 * a * c
        if discriminant >= 0:
            s = isqrt(discriminant)
            yield (-b - s) // (2 * a)
            yield (-b + s) // (2 * a)
    elif b:
        yield (-c) // b


def polynomial(node, at):
    if type(node) is int:
        return (node,)
    if node == "x":
        return (0, 1)
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        y = (a * at + b) * at + c
        select = {"<": y < 0, "<=": y <= 0, "==": y == 0,
                  "!=": y != 0, ">=": y >= 0, ">": y > 0}[op]
        return polynomial(yes if select else no, at)
    op, left, right = node
    p, q = polynomial(left, at), polynomial(right, at)
    if op == "*":
        product = [0] * (len(p) + len(q) - 1)
        for i, x in enumerate(p):
            for j, y in enumerate(q):
                product[i + j] += x * y
        return tuple(product)
    sign = 1 if op == "+" else -1
    return tuple(x + sign * y for x, y in zip_longest(p, q, fillvalue=0))


def prefix(poly, end):
    # Telescoping (x+1)^(k+1) - x^(k+1) recovers the next power sum
    # from all lower ones. Prefixes only cover nonnegative indices.
    assert end >= 0
    sums = []
    total = 0
    for k, coefficient in enumerate(poly):
        lower = sum(comb(k + 1, j) * value for j, value in enumerate(sums))
        numerator = end**(k + 1) - lower
        value = numerator // (k + 1)
        assert value * (k + 1) == numerator
        sums.append(value)
        total += coefficient * value
    return total


def independent(n, expr, guards):
    points = {-2, -1, 0, n}
    for guard in guards:
        for bucket in root_buckets(*guard):
            # Isolate each candidate integer root and its adjacent gaps.
            points.update(x for x in range(bucket - 1, bucket + 3) if x < n)
    edges = sorted(points)
    # The unbounded interval left of the first cut has no further root.
    assert not any(polynomial(expr, edges[0] - 1))
    total = 0
    outsider = 0
    for lo, hi in zip(edges, edges[1:]):
        poly = polynomial(expr, lo)
        assert poly == polynomial(expr, hi - 1)
        if lo < -1:
            assert not any(poly)
        elif lo == -1:
            assert hi == 0
            outsider = sum(v * (-1)**k for k, v in enumerate(poly))
        else:
            total += prefix(poly, hi) - prefix(poly, lo)
    assert outsider != 0
    return total


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(case) is tuple and len(case) == 4 for case in data)
    assert len({case[0] for case in data}) == 8
    assert sum(n >= 10**15 - 3 for _, n, _, _ in data) >= 3
    assert {0, 1} <= {n for _, n, _, _ in data}
    nested = False
    for label, n, expr, expected in data:
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isalpha() and len(label) <= 40
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        guards = []
        degree, depth, size = dimensions(expr, guards)
        assert degree <= 8 and depth <= 24 and size <= 95
        nested |= len(guards) > 1
        result = independent(n, expr, guards)
        assert result == expected, (label, result, expected)
    assert nested
    print("Eight exact totals and all negative-index exclusions passed")


if __name__ == "__main__":
    check()
