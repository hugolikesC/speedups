"""Cross-check the expression, the nested loops and physical mark positions."""

import sys
from itertools import combinations
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _squared_error, direct, generate


def shape(expr, indices):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        indices.add(expr[1])
        return 1, 1, 1
    op, left, right = expr
    assert type(op) is str and op in ("+", "-", "*")
    a, b, c = shape(left, indices)
    x, y, z = shape(right, indices)
    return a + x + 1, max(b, y) + 1, c + z if op == "*" else max(c, z)


def validate(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 2 and job == generate(seed, n)
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1))
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in bounds)
    indices = set()
    nodes, depth, degree = shape(expr, indices)
    assert nodes <= 63 and depth <= 24 and degree == 4 and indices == {0, 1}
    assert expr == generate(seed, 0)[1]
    return job


def general(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}

    def value(node, position):
        if type(node) is int:
            return node
        if node[0] == "var":
            return position[node[1]]
        op, x, y = node
        return operations[op](value(x, position), value(y, position))

    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(x * c for x, c in zip(prefix, row[1:]))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def measured(n, slope, curvature):
    # Construct each absolute position in nanometres, then subtract ideal spacing.
    marks = [i * 1_000_000 + slope * i + curvature * i ** 2 for i in range(n)]
    return sum((marks[j] - marks[i] - (j - i) * 1_000_000) ** 2
               for i, j in combinations(range(n), 2))


def check():
    # The five position errors are 0, -2, -2, 0, 4. Four gaps of two,
    # two gaps of four and two gaps of six contribute. Two gaps are zero.
    hand = ((5,), (0, 1)), _squared_error(-3, 1)
    assert direct(*hand) == general(*hand) == 4 * 4 + 2 * 16 + 2 * 36 == 120
    curves = set()
    for seed in (*range(24), -33, 2**75 + 3):
        for n in range(9):
            bounds, expr = validate(seed, n)
            _, slope, (_, curvature, _) = expr[1][2]
            curves.add((slope, curvature))
            answer = direct(bounds, expr)
            assert type(answer) is int
            assert answer == general(bounds, expr) == measured(n, slope, curvature)
    assert len(curves) >= 20
    assert min(c for _, c in curves) < 0 < max(c for _, c in curves)
    validate(21, 10**12)


if __name__ == "__main__":
    check()
    print("234 small jobs, the hand calculation and the large input schema passed")
