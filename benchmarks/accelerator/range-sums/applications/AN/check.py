"""Check the gallery geometry with a general small-loop interpreter."""

from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_tree(expr, used, depth=1):
    assert depth <= 24
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 0
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 3
        used.add(expr[1])
        return 1, 1
    op, x, y = expr
    assert op in ("+", "-", "*")
    a, dx = inspect_tree(x, used, depth + 1)
    b, dy = inspect_tree(y, used, depth + 1)
    return a + b + 1, dx + dy if op == "*" else max(dx, dy)


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1), (1, 0, 1))
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
    used = set()
    nodes, degree = inspect_tree(expr, used)
    assert nodes <= 63 and degree == 1 and used == {0, 1, 2}


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    a, b = value(left, point), value(right, point)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def enumerate_small(bounds, expr):
    assert bounds[0][0] <= 8
    cuts = []

    def visit(prefix):
        if len(prefix) == len(bounds):
            cuts.append(value(expr, prefix))
            return
        row = bounds[len(prefix)]
        stop = row[0] + sum(rate * index for rate, index in zip(row[1:], prefix))
        for index in range(stop):
            visit(prefix + (index,))

    visit(())
    return cuts


def main():
    # With two tiers there is one lamp above three. The lower row at
    # the front has a second lamp 115 mm farther along the channel.
    hand = generate(0, 2)
    assert enumerate_small(*hand) == [100, 170, 310, 425]
    assert direct(*hand) == 1005

    designs = set()
    for seed in (*range(-10, 12), 10**32 + 91, -(10**23 + 7)):
        design = generate(seed, 0)[1]
        designs.add(design)
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n) and job[1] == design
            validate(job, n)
            cuts = enumerate_small(*job)
            assert len(cuts) == comb(n + 2, 3) and all(mm > 0 for mm in cuts)
            total = direct(*job)
            assert type(total) is int and total == sum(cuts)
    assert len(designs) > 1

    large = generate(29, 10**12)
    validate(large, 10**12)
    assert large[1] == generate(29, 1)[1]
    print("216 small batches, the hand cut list and maximum-size generation passed.")


if __name__ == "__main__":
    main()
