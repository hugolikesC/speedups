"""Verify the fixtures from root neighborhoods and independent interpolation."""

from math import comb, isqrt
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


RELATIONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
             ">=": operator.ge, "==": operator.eq, "!=": operator.ne}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def validate(node, guards):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in RELATIONS
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        guards.append((op, a, b, c))
    else:
        op, left, right = node
        assert op in OPS
    size1, depth1, d1 = validate(left, guards)
    size2, depth2, d2 = validate(right, guards)
    degree = d1 + d2 if node[0] == "*" else max(d1, d2)
    return 1 + size1 + size2, 1 + max(depth1, depth2), degree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        take = RELATIONS[op]((a * x + b) * x + c, 0)
        return literal(yes if take else no, x)
    op, left, right = node
    return OPS[op](literal(left, x), literal(right, x))


def cuts(n, guards):
    points = {0, n}
    for _, a, b, c in guards:
        if a:
            disc = b * b - 4 * a * c
            if disc < 0:
                continue
            root = isqrt(disc)
            # Replacing sqrt(disc) by its floor moves a real root by less
            # than one. Include each possible floor and its successor.
            for numerator in (-b - root, -b + root):
                q = numerator // (2 * a)
                points.update((q - 1, q, q + 1, q + 2))
        elif b:
            q = -c // b
            points.update((q, q + 1))
    return sorted(p for p in points if 0 <= p <= n)


def interval(node, lo, hi):
    length = hi - lo
    if length <= 9:
        return sum(literal(node, i) for i in range(lo, hi))
    values = [literal(node, lo + j) for j in range(9)]
    total = last = 0
    for order in range(9):
        total += comb(length, order + 1) * values[0]
        last += comb(length - 1, order) * values[0]
        values = [v - u for u, v in zip(values, values[1:])]
    assert last == literal(node, hi - 1)
    return total


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels = set()
    operators = set()
    lengths = []
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, n, node, expected = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in labels and len(label) <= 12
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        lengths.append(n)
        guards = []
        count, depth, degree = validate(node, guards)
        assert count <= 95 and depth <= 24 and degree == 8
        operators.update(g[0] for g in guards)
        points = cuts(n, guards)
        actual = sum(interval(node, l, r) for l, r in zip(points, points[1:]))
        assert actual == expected, (label, actual, expected)
    assert 1 in lengths and sum(n >= 10**15 - 5 for n in lengths) == 6
    assert operators == set(RELATIONS)


if __name__ == "__main__":
    check()
