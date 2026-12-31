"""Validate the range expression and the per-repeat meaning of its sum."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import _expression, direct, generate


def tiny_sum(bounds, expr):
    positions = []

    def term(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        op, a, b = node
        x, y = term(a), term(b)
        if op == "+":
            return x + y
        if op == "-":
            return x - y
        assert op == "*"
        return x * y

    def visit():
        depth = len(positions)
        if depth == len(bounds):
            return term(expr)
        row = bounds[depth]
        stop = row[0] + sum(row[i + 1] * v for i, v in enumerate(positions))
        assert 0 <= stop <= 8
        total = 0
        for i in range(stop):
            positions.append(i)
            total += visit()
            positions.pop()
        return total

    return visit()


def per_repeat(n, slope, curvature):
    # Build each sample from its first repeat and add successive pitch errors.
    assert 0 <= n <= 8
    total = 0
    for first in range(n):
        error = 0
        for i in range(first, n):
            error += slope + curvature * (2 * i + 1)
            total += error ** 2
    return total


def inspect_tree(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int
        return 1, 1, 1, {node[1]}
    op, x, y = node
    assert op in ("+", "-", "*")
    size_x, height_x, deg_x, fields_x = inspect_tree(x)
    size_y, height_y, deg_y, fields_y = inspect_tree(y)
    degree = deg_x + deg_y if op == "*" else max(deg_x, deg_y)
    return size_x + size_y + 1, max(height_x, height_y) + 1, degree, fields_x | fields_y


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(v) is int for v in row)
    size, height, degree, fields = inspect_tree(expr)
    assert size <= 63 and height <= 24 and degree == 4 and fields == {0, 1}


def main():
    # Mark offsets 0, -3, -4, -3 give window errors -3, -4, -1, -3, 0, 1.
    example = (((3,), (1, 1)), _expression(-4, 1))
    assert direct(*example) == tiny_sum(*example) == per_repeat(3, -4, 1) == 36
    profiles = set()
    for seed in tuple(range(-8, 15)) + (2 ** 89 + 3, -(2 ** 157 + 1)):
        formula = generate(seed, 0)[1]
        profiles.add(formula)
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == formula
            rate = formula[1][2]
            answer = direct(*job)
            assert type(answer) is int and answer >= 0
            assert answer == tiny_sum(*job) == per_repeat(n, rate[1], rate[2][1])
    assert len(profiles) > 1
    huge = generate(31, 10 ** 12)
    validate(huge, 10 ** 12)
    assert huge[1] == generate(31, 4)[1]


if __name__ == "__main__":
    main()
