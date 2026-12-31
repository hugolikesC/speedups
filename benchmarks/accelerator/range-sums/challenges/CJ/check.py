"""Validate the fixtures without any candidate solver or large traversal."""

from itertools import product
from math import comb, prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(node, d):
    # Count structural occurrences even if immutable subtrees are shared.
    if type(node) is int:
        assert -1000000 <= node <= 1000000
        return 1, 1, 0, (0,) * d
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < d
        return 1, 1, 1, tuple(int(axis == node[1]) for axis in range(d))
    assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, h, p, xs = shape(node[1], d)
    b, k, q, ys = shape(node[2], d)
    combine = int.__add__ if node[0] == "*" else max
    return a + b + 1, max(h, k) + 1, combine(p, q), tuple(map(combine, xs, ys))


def value(node, positions):
    if type(node) is int:
        return node
    if node[0] == "var":
        return positions[node[1]]
    a = value(node[1], positions)
    b = value(node[2], positions)
    if node[0] == "+":
        return a + b
    if node[0] == "-":
        return a - b
    return a * b


def literal(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return value(expr, prefix)
    base, *weights = bounds[len(prefix)]
    stop = base + sum(x * w for x, w in zip(prefix, weights))
    assert 0 <= stop <= 128
    return sum(literal(bounds, expr, prefix + (x,)) for x in range(stop))


def resize(bounds, origin, size):
    return tuple(((row[0] - origin + size if row[0] >= origin else row[0]),) + row[1:]
                 for row in bounds)


def extrapolate(bounds, expr, origin, degree):
    # One sum over an affine range adds at most one polynomial degree.
    # Use an extra sample to check that the next difference vanishes.
    values = [literal(resize(bounds, origin, i), expr) for i in range(degree + 2)]
    answer = 0
    for order in range(degree + 1):
        answer += comb(origin, order) * values[0]
        values = [y - x for x, y in zip(values, values[1:])]
    assert values == [0]
    return answer


def cubic_weights(n):
    # Sum a cubic over range(n) using its values at 0, 1, 2 and 3.
    # The r-th forward difference has weight C(n,r+1) in this sum.
    return tuple(sum((-1)**(r - j) * comb(r, j) * comb(n, r + 1)
                     for r in range(j, 4)) for j in range(4))


def box_check(bounds, expr, powers):
    # The last loop raises each earlier degree by at most powers[-1]+1.
    assert len(bounds) == 5 and max(powers[:-1]) + powers[-1] + 1 <= 3
    assert all(row[0] >= 4 and not any(row[1:]) for row in bounds[:-1])
    weights = [cubic_weights(row[0]) for row in bounds[:-1]]
    total = 0
    for point in product(range(4), repeat=4):
        factor = prod(w[x] for w, x in zip(weights, point))
        total += factor * literal(bounds, expr, point)
    return total


def check():
    items = cases()
    assert len(items) == 8 and cases() == items
    assert len({label for label, _, _, _ in items}) == 8
    assert len({(bounds, expr) for _, bounds, expr, _ in items}) == 8
    huge = 0
    for case in items:
        assert type(case) is tuple and len(case) == 4
        label, bounds, expr, expected = case
        assert type(label) is str and label and label.isascii() and label.isprintable()
        assert type(expected) is int
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(v) is int for v in row)
            assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
        assert any(sum(v != 0 for v in row[1:]) >= 2 for row in bounds)
        nodes, depth, degree, powers = shape(expr, len(bounds))
        assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
        if label == "last-point":
            assert (nodes, depth, degree) == (63, 24, 7)
        large = [row[0] for row in bounds if row[0] >= 10**12]
        if not large:
            actual = literal(bounds, expr)
        else:
            huge += 1
            origin = min(large)
            if label == "weighted-box":
                small = resize(bounds, origin, 4)
                assert box_check(small, expr, powers) == literal(small, expr)
                actual = box_check(bounds, expr, powers)
            else:
                actual = extrapolate(bounds, expr, origin, degree + len(bounds))
        assert actual == expected, (label, actual, expected)
    assert huge >= 3


if __name__ == "__main__":
    check()
