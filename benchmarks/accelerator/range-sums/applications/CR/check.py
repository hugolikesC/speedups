"""Compare the booking loop with an independent nested-range evaluator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def value(expr, indices):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return indices[expr[1]]
    op, x, y = expr
    a, b = value(x, indices), value(y, indices)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def tiny(bounds, expr):
    assert bounds[0][0] <= 8

    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        bound = bounds[len(prefix)]
        stop = bound[0] + sum(c * index for c, index in zip(bound[1:], prefix))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def inspect_tree(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0, set()
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in range(3)
        return 1, 1, 1, {expr[1]}
    op, left, right = expr
    assert op in ("+", "-", "*")
    ln, lh, ld, lv = inspect_tree(left)
    rn, rh, rd, rv = inspect_tree(right)
    degree = ld + rd if op == "*" else max(ld, rd)
    return ln + rn + 1, 1 + max(lh, rh), degree, lv | rv


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (2, 1), (0, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(c) is int for c in row)
    nodes, depth, degree, fields = inspect_tree(expr)
    assert nodes <= 63 and depth <= 24 and degree == 1 and fields == {0, 1, 2}


def main():
    # Seed zero gives three minutes per clock and a thirty-second reset.
    # The next session adds fifteen seconds to each player's clock.
    # The rank gaps in the second session are one, two and one.
    demo = generate(0, 2)
    assert direct(*demo) == tiny(*demo) == 395 + 425 + 430 + 425 == 1675

    seeds = (0, 1, 7, 28, 140, -1) + tuple(29 * i + 9 for i in range(18))
    policies = set()
    for seed in seeds:
        policy = generate(seed, 0)[1]
        policies.add(policy)
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n)
            assert job[1] == policy
            validate(job, n)
            actual = direct(*job)
            assert type(actual) is int and actual == tiny(*job)
    assert len(policies) == len(seeds)

    maximum = generate(-1, 10**12)
    validate(maximum, 10**12)
    assert maximum[1] == generate(-1, 0)[1]


if __name__ == "__main__":
    main()
