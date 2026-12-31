"""Verify the schema and recover the large answers from tiny literal sums."""

from math import comb
from operator import add, mul, sub
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def shape(expr, dimensions):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and expr and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int
        assert 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    n, h, a = shape(expr[1], dimensions)
    m, k, b = shape(expr[2], dimensions)
    degree = a + b if expr[0] == "*" else max(a, b)
    return 1 + n + m, 1 + max(h, k), degree


def literal(bounds, expr):
    operators = {"+": add, "-": sub, "*": mul}
    budget = 2048

    def value(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        return operators[op](value(left, point), value(right, point))

    def visit(point):
        nonlocal budget
        if len(point) == len(bounds):
            return value(expr, point)
        row = bounds[len(point)]
        stop = row[0] + sum(c * x for c, x in zip(row[1:], point))
        budget -= stop
        assert budget >= 0
        return sum(visit(point + (i,)) for i in range(stop))

    return visit(())


def interpolate(samples, n):
    # Lagrange basis on 0..m, evaluated only to the right of the nodes.
    m = len(samples) - 1
    assert n > m
    return sum(y * (-1)**(m - j) * comb(n, j) * comb(n - j - 1, m - j)
               for j, y in enumerate(samples))


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    labels = set()
    inputs = set()
    large = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        name, bounds, expr, expected = record
        assert type(name) is str and name.isascii() and name.isprintable()
        assert 0 < len(name) <= 32 and name not in labels
        labels.add(name)
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(c) is int for c in row)
            assert 0 <= row[0] <= 10**15 and all(0 <= c <= 8 for c in row[1:])
        nodes, depth, degree = shape(expr, len(bounds))
        assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))
        assert type(expected) is int
        if name == "full tree":
            assert (nodes, depth, degree) == (63, 24, 9)
        n = bounds[0][0]
        if n < 10**12:
            assert literal(bounds, expr) == expected, name
            continue
        large += 1
        # Only the first stop changes. Summing over a nonnegative affine
        # range increases polynomial degree by at most one per dimension.
        order = degree + len(bounds)
        samples = [literal(((k,),) + bounds[1:], expr) for k in range(order + 1)]
        for k in (order + 1, 15):
            assert literal(((k,),) + bounds[1:], expr) == interpolate(samples, k), name
        assert interpolate(samples, n) == expected, name
    assert large >= 3
    print(f"Verified {len(records)} cases including {large} huge stops")


if __name__ == "__main__":
    main()
