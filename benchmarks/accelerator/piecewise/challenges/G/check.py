"""Check exact totals using monotone integer searches and finite differences."""

from math import comb, isqrt
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(node, tests):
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
        assert all(type(t) is int and abs(t) <= 10**30 for t in (a, b, c))
        tests.append((a, b, c))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    p, h, u = shape(left, tests)
    q, k, v = shape(right, tests)
    degree = p + q if node[0] == "*" else max(p, q)
    return degree, 1 + max(h, k), 1 + u + v


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        y = a * x * x + b * x + c
        hit = {"<": y < 0, "<=": y <= 0, "==": y == 0,
               "!=": y != 0, ">=": y >= 0, ">": y > 0}[op]
        return literal(yes if hit else no, x)
    a = literal(node[1], x)
    b = literal(node[2], x)
    if node[0] == "+":
        return a + b
    if node[0] == "-":
        return a - b
    return a * b


def cuts(n, a, b, c):
    # Negation preserves the locations of all sign changes. For a convex
    # quadratic, the forward difference is 2*a*x + a + b.
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c
    split = min(n, max(0, -((a + b) // (2 * a)))) if a else 0
    yield split
    for start, stop, direction in ((0, split, -1), (split, n, 1)):
        # On each half the directed value increases or stays level.
        # First nonnegative and first positive isolate all integer zeros.
        for threshold in (0, 1):
            lo, hi = start, stop
            while lo < hi:
                mid = (lo + hi) // 2
                if direction * ((a * mid + b) * mid + c) < threshold:
                    lo = mid + 1
                else:
                    hi = mid
            yield lo


def total(n, expr, degree, tests):
    points = {0, n}
    for a, b, c in tests:
        points.update(cuts(n, a, b, c))
    edges = sorted(points)
    answer = 0
    for lo, hi in zip(edges, edges[1:]):
        # The active expression is polynomial throughout this interval.
        # Sum the Newton basis over its exact length, using at most nine
        # literal costs even for a very long piece.
        row = [literal(expr, x) for x in range(lo, min(hi, lo + degree + 1))]
        order = 1
        while row:
            answer += row[0] * comb(hi - lo, order)
            row = [b - a for a, b in zip(row, row[1:])]
            order += 1
    return answer


def check_cuts():
    for a in (-3, -1, 0, 1, 3):
        for b in (-11, -4, -1, 0, 5):
            for c in (-6, -1, 0, 1, 12):
                points = set(cuts(20, a, b, c))
                previous = (c > 0) - (c < 0)
                for x in range(1, 20):
                    value = a * x * x + b * x + c
                    sign = (value > 0) - (value < 0)
                    assert sign == previous or x in points
                    previous = sign


def check():
    check_cuts()
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(case) is tuple and len(case) == 4 for case in data)
    assert len({case[0] for case in data}) == len(data)
    assert sum(n >= 10**15 - 3 for _, n, _, _ in data) >= 3
    assert any(n <= 1 for _, n, _, _ in data)
    near = multiple = 0
    for label, n, expr, expected in data:
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 40
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        tests = []
        degree, depth, count = shape(expr, tests)
        assert degree <= 8 and depth <= 24 and count <= 95
        multiple += len(tests) > 1
        for a, b, c in tests:
            disc = b * b - 4 * a * c
            if disc > 0:
                root = isqrt(disc)
                near += min(disc - root**2, (root + 1)**2 - disc) in (1, 4)
        actual = total(n, expr, degree, tests)
        assert actual == expected, (label, actual, expected)
    assert near >= 6 and multiple >= 2
    print(f"All eight totals matched with {near} near-square discriminants")


if __name__ == "__main__":
    check()
