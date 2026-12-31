"""Independent recursive evaluation of tiny loop specifications."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def value(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, left, right = expr
    a = value(left, positions)
    b = value(right, positions)
    if op == "*":
        return a * b
    if op == "+":
        return a + b
    assert op == "-"
    return a - b


def evaluate(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c * x for c, x in zip(row[1:], prefix))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0, set()
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1, {expr[1]}
    op, left, right = expr
    assert op in ("+", "-", "*")
    a, b, x, u = shape(left)
    c, d, y, v = shape(right)
    degree = x + y if op == "*" else max(x, y)
    return a + c + 1, max(b, d) + 1, degree, u | v


def check_job(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 2 and job == generate(seed, n)
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    nodes, depth, degree, variables = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree == 1 and variables == {0, 1}
    assert expr == generate(seed, 0)[1]
    actual = direct(bounds, expr)
    assert type(actual) is int and actual == evaluate(bounds, expr)
    return expr


def main():
    # With three 20 ms blocks and 100 ms of silence before each preview,
    # three windows play for 120 ms, two for 140 ms and one for 160 ms.
    hand = generate(0, 3)
    assert direct(*hand) == evaluate(*hand) == 3 * 120 + 2 * 140 + 160 == 800
    assert direct(*generate(0, 0)) == 0
    assert direct(*generate(0, 1)) == 120

    profiles = set()
    for seed in (*range(-15, 15), -(10**36), 10**36 + 1):
        for n in range(9):
            profiles.add(check_job(seed, n))
    assert len(profiles) == 30

    bounds, expr = generate(-13, 10**12)
    assert bounds == ((10**12,), (1, 1)) and expr == generate(-13, 3)[1]
    print("288 tiny queries, all 30 profiles, hand total and generation boundary passed.")


if __name__ == "__main__":
    main()
