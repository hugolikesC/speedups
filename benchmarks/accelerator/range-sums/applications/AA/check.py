"""Tiny checks using the supplied expression and a general loop evaluator."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node, d):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < d
        return 1, 1, 1, {node[1]}
    op, a, b = node
    assert op in ("+", "-", "*")
    na, ha, da, va = shape(a, d)
    nb, hb, db, vb = shape(b, d)
    degree = da + db if op == "*" else max(da, db)
    return 1 + na + nb, 1 + max(ha, hb), degree, va | vb


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    nodes, depth, degree, positions = shape(expr, len(bounds))
    assert nodes <= 63 and depth <= 24 and degree == 2 and positions == {0, 1}


def evaluate(bounds, expr):
    assert bounds[0][0] <= 8

    def value(node, prefix):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, a, b = node
        left, right = value(a, prefix), value(b, prefix)
        if op == "-":
            return left - right
        if op == "+":
            return left + right
        assert op == "*"
        return left * right

    def subtotal(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(weight * item for weight, item in zip(row[1:], prefix))
        return sum(subtotal(prefix + (j,)) for j in range(stop))

    return subtotal(())


def main():
    # Three passes of 20 mm, two 2 mm turns and two 50 mm tails give
    # 164 mm in the first block. Subsequent rows take four and five passes.
    for seed, blocks in ((0, ((164,), (186, 206), (208, 233, 258))),
                         (-1, ((592,), (748, 869)))):
        expected = 0
        for n, lengths in enumerate(blocks, 1):
            expected += sum(lengths)
            job = generate(seed, n)
            assert direct(*job) == evaluate(*job) == expected

    rng = Random(350109)
    seeds = [0, 1, -1, 98765] + [rng.randint(-10**18, 10**18) for _ in range(24)]
    for seed in seeds:
        _, formula = generate(seed, 0)
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == formula
            actual = direct(*job)
            assert type(actual) is int and actual == evaluate(*job)

    large = generate(0, 10**12)
    validate(large, 10**12)
    assert large[1] == generate(0, 3)[1]


if __name__ == "__main__":
    main()
