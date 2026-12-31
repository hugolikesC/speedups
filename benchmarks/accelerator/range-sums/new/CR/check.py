"""Independent interpretation of small nested ranges and expression trees."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(tree, point):
    if type(tree) is int:
        return tree
    if tree[0] == "var":
        return point[tree[1]]
    op, left, right = tree
    x, y = evaluate(left, point), evaluate(right, point)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def tiny(bounds, tree):
    assert bounds[0][0] <= 8

    def descend(prefix):
        if len(prefix) == len(bounds):
            return evaluate(tree, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(a * i for a, i in zip(row[1:], prefix))
        return sum(descend(prefix + (i,)) for i in range(stop))

    return descend(())


def shape(tree):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 0, set()
    assert type(tree) is tuple
    if tree[0] == "var":
        assert len(tree) == 2 and type(tree[1]) is int and tree[1] in (0, 1)
        return 1, 1, 1, {tree[1]}
    op, a, b = tree
    assert op in ("+", "-", "*")
    n, h, p, x = shape(a)
    m, g, q, y = shape(b)
    return n + m + 1, 1 + max(h, g), p + q if op == "*" else max(p, q), x | y


def check_schema(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(c) is int for c in row)
    nodes, depth, degree, variables = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree == 4 and variables == {0, 1}


def main():
    # At seed zero, 2 x 15, 3 x 16 and 4 x 17 give 30, 48 and 68 seconds.
    # The three pairwise gaps are 18, 38 and 20 seconds.
    example = generate(0, 3)
    assert direct(*example) == tiny(*example) == 18**2 + 38**2 + 20**2 == 2168

    profiles = set()
    for seed in range(-70, 70):
        policy = generate(seed, 0)[1]
        profiles.add(policy)
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n) and job[1] == policy
            check_schema(job, n)
            result = direct(*job)
            assert type(result) is int and result == tiny(*job)
            assert (result == 0) == (n < 2)
    assert len(profiles) == 4 * 7 * 5

    large = generate(-1, 10**12)
    check_schema(large, 10**12)
    assert large[1] == generate(-1, 0)[1]


if __name__ == "__main__":
    main()
