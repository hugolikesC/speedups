"""Verify the literal loop with a recursive evaluator and whole-tread geometry."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    x = evaluate(left, point)
    y = evaluate(right, point)
    if op == "*":
        return x * y
    if op == "+":
        return x + y
    assert op == "-"
    return x - y


def tiny_sum(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(c * v for c, v in zip(row[1:], prefix))
    assert 0 <= stop <= 8
    return sum(tiny_sum(bounds, expr, prefix + (i,)) for i in range(stop))


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    a, b, c = shape(left)
    x, y, z = shape(right)
    return 1 + a + x, 1 + max(b, y), c + z if op == "*" else max(c, z)


def validate(seed, n):
    bounds, expr = generate(seed, n)
    assert generate(seed, n) == (bounds, expr)
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    count, depth, degree = shape(expr)
    assert count <= 63 and depth <= 24 and 1 <= degree <= 5
    return bounds, expr


def compare(seed, n):
    bounds, expr = validate(seed, n)
    assert expr == generate(seed, 0)[1]
    actual = direct(bounds, expr)
    assert type(actual) is int and actual == tiny_sum(bounds, expr)
    return actual


def whole_treads(n, width, base, growth, taper):
    # Measure each entire tread as a rectangle and a triangular extension.
    total = 0
    for i in range(n):
        span = (i + 1) * width
        rectangle = span * (base + i * growth)
        triangle = span * ((i + 1) * taper) // 2
        total += rectangle + triangle
    return total


def main():
    # Two treads with 100 mm panels. The first spans depths 200 to 202.
    # The second spans 205 to 207 and 207 to 209, all in millimetres.
    assert compare(0, 2) == 20_100 + 20_600 + 20_800 == 61_500
    for seed in (-10**20, -19, -1, 0, 71, 10**21 + 1):
        for n in range(9):
            compare(seed, n)
    profiles = product(range(2, 7), range(5, 12, 2), range(200, 280, 10), range(100, 201, 20))
    for seed, (taper, growth, base, width) in enumerate(profiles):
        n = 2 + seed % 7
        assert compare(seed, n) == whole_treads(n, width, base, growth, taper)
    _, expr = validate(37, 10**12)
    assert expr == generate(37, 3)[1]


if __name__ == "__main__":
    main()
