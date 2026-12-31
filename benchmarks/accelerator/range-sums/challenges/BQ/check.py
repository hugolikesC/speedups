"""Check large totals by interpolating only literal small loop executions."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def families():
    # Each shape is affine in one nonnegative parameter. Reproduce
    # the full shape before interpolating any values of its sum.
    return {
        "ninth falling": (10**15, lambda t: ((t,),)),
        "eightfold shift": (2**49 - 1, lambda t: ((t,), (t + 1, 8))),
        "negative tail": (10**15 - 3, lambda t: ((t,), (t + 3, 1))),
        "one extra strip": (10**14 + 17, lambda t: ((t,), (t + 1, 0), (t + 2, 1, 1))),
        "paired offsets": (10**15 - 1, lambda t: (
            (t,), (t, 0), (t + 1, 3, 0), (t + 1, 0, 3, 0))),
        "split gaps": (2**48 + 37, lambda t: (
            (t,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))),
        "empty first branch": (10**12 + 11, lambda t: (
            (t,), (2, 0), (0, 0, 7), (t + 4, 0, 0, 1), (1, 0, 0, 0, 1))),
        "scaled imbalance": (2**48 + 7, lambda t: ((2 * t + 1,), (t + 2, 0))),
    }


def validate_bounds(bounds):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(n) is int for n in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])


def validate_expr(node, dim):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple and node and type(node[0]) is str
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < dim
        return 1, 1, 1
    assert len(node) == 3 and node[0] in ("+", "-", "*")
    n, h, p = validate_expr(node[1], dim)
    m, k, q = validate_expr(node[2], dim)
    return n + m + 1, max(h, k) + 1, p + q if node[0] == "*" else max(p, q)


def simulate(bounds, expr):
    validate_bounds(bounds)
    budget = 20000
    indices = [0] * len(bounds)

    def evaluate(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return indices[node[1]]
        left, right = evaluate(node[1]), evaluate(node[2])
        if node[0] == "+":
            return left + right
        if node[0] == "-":
            return left - right
        return left * right

    def loop(axis):
        nonlocal budget
        if axis == len(bounds):
            return evaluate(expr)
        rule = bounds[axis]
        stop = rule[0]
        for j in range(axis):
            stop += rule[j + 1] * indices[j]
        budget -= stop
        if budget < 0:
            raise AssertionError("scaled simulation exceeds prefix limit")
        total = 0
        for index in range(stop):
            indices[axis] = index
            total += loop(axis + 1)
        return total

    return loop(0)


def reconstruct(make_bounds, expr, order, target):
    # Summation over one index raises total degree by at most one.
    # Sample one extra point to check the resulting degree bound.
    samples = [simulate(make_bounds(t), expr) for t in range(order + 2)]
    total = 0
    weight = 1
    for k in range(order + 1):
        total += weight * samples[0]
        weight, remainder = divmod(weight * (target - k), k + 1)
        assert remainder == 0
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0]
    return total


def check():
    jobs = cases()
    specs = families()
    assert jobs == cases() and len(jobs) == len(specs) == 8
    seen = set()
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, bounds, expr, expected = job
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label in specs
        target, build = specs.pop(label)
        validate_bounds(bounds)
        assert bounds[0][0] >= 10**12 and bounds == build(target)
        assert type(expected) is int
        count, depth, degree = validate_expr(expr, len(bounds))
        assert count <= 63 and depth <= 24 and degree + len(bounds) <= 10
        assert (bounds, expr) not in seen
        seen.add((bounds, expr))
        actual = reconstruct(build, expr, degree + len(bounds), target)
        assert actual == expected, (label, actual, expected)
    assert len(seen) == 8 and not specs
    print("Eight schemas and eight independent totals checked")


if __name__ == "__main__":
    check()
