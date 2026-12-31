"""Verify literal nested ranges, timing units and seat ordering."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import _formula, direct, generate


def tiny_sum(bounds, expr):
    prefix = []
    assert bounds[0][0] <= 8

    def read(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, a, b = node
        left, right = read(a), read(b)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        assert op == "*"
        return left * right

    def visit(depth):
        if depth == len(bounds):
            return read(expr)
        row = bounds[depth]
        stop = row[0]
        for i in range(depth):
            stop += row[i + 1] * prefix[i]
        assert 0 <= stop <= 8
        result = 0
        for position in range(stop):
            prefix.append(position)
            result += visit(depth + 1)
            prefix.pop()
        return result

    return visit(0)


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int
        return 1, 1, 1, {node[1]}
    op, x, y = node
    assert op in ("+", "-", "*")
    nx, hx, dx, ix = shape(x)
    ny, hy, dy, iy = shape(y)
    degree = dx + dy if op == "*" else max(dx, dy)
    return nx + ny + 1, max(hx, hy) + 1, degree, ix | iy


def check_schema(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1), (0, 0, 1))
    assert all(type(row) is tuple and all(type(c) is int for c in row) for row in bounds)
    count, height, degree, variables = shape(expr)
    assert count <= 63 and height <= 24 and degree == 2
    assert variables == {0, 1, 2}


def main():
    # In right, controller, left order the four lags are -5, -17, 5 and -5.
    example = (((4,), (0, 1), (0, 0, 1)), _formula(100, 10, 103, 12))
    assert direct(*example) == tiny_sum(*example) == 364
    seeds = list(range(-11, 12)) + [2 ** 125 + 3, -(2 ** 90 + 7)]
    profiles = set()
    for seed in seeds:
        profile = generate(seed, 0)[1]
        profiles.add(profile)
        for n in range(9):
            job = generate(seed, n)
            check_schema(job, n)
            assert job == generate(seed, n) and job[1] == profile
            actual = direct(*job)
            assert type(actual) is int and actual >= 0
            assert actual == tiny_sum(*job), (seed, n, actual)
            if n < 3:
                assert actual == 0
            # Reversing the row and exchanging the devices negates each
            # individual lag and preserves its square.
            _, left, right = profile[1]
            reflected = _formula(right[1], right[2][1], left[1], left[2][1])
            assert direct(job[0], reflected) == actual
    assert len(profiles) > 1
    large = generate(19, 10 ** 12)
    check_schema(large, 10 ** 12)
    assert large[1] == generate(19, 5)[1]


if __name__ == "__main__":
    main()
