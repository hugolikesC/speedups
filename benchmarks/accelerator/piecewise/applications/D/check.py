"""Check the expression independently of the incremental invoice loop."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}
REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def shape(tree, tests):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert type(op) is str and op in REL
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        tests.append(tree)
    else:
        op, left, right = tree
        assert op in ARITH
    nl, hl, dl = shape(left, tests)
    nr, hr, dr = shape(right, tests)
    degree = dl + dr if tree[0] == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return literal(yes if REL[op](a * x**2 + b * x + c, 0) else no, x)
    op, left, right = tree
    return ARITH[op](literal(left, x), literal(right, x))


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and pair == generate(seed, n)
    count, tree = pair
    assert type(count) is int and count == n
    tests = []
    nodes, depth, degree = shape(tree, tests)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(tests) == len(set(tests)) <= 6
    assert any(node[2] for node in tests)
    assert all(node[5] != node[6] for node in tests)
    return tree


def cartons(start, lots):
    return lots * start + lots * (lots - 1) // 2


def large_samples(start, n, plan):
    # Locate the first eligible shipment for each contract rule without
    # inspecting any coefficients or using the generator's rounded targets.
    samples = {0, 1, n // 2, n - 2, n - 1, 47 - start, 48 - start, 49 - start}
    for minimum, numerator, denominator in ((250, 1, 5), (1000, 3, 4)):
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            cumulative = cartons(start, mid + 1)
            if cumulative >= minimum and denominator * cumulative >= numerator * plan:
                hi = mid
            else:
                lo = mid + 1
        assert 0 < lo < n - 1
        samples.update((lo - 1, lo, lo + 1))
    return (x for x in samples if 0 <= x < n)


def point_total(seed, n, tree, sample_only=False):
    _, (_, (_, start, _), price), fee = tree
    upper, regular = price[-2:]
    bulk, reduced = upper[-2:]
    handling = fee[-2]
    assert 20 <= start <= 55 and 0 < bulk < reduced < regular
    plan = cartons(start, n)
    samples = large_samples(start, n, plan) if sample_only else range(n)
    total = 0
    for x in samples:
        shipped = cartons(start, x + 1)
        if shipped >= 1000 and 4 * shipped >= 3 * plan:
            rate = bulk
        elif shipped >= 250 and 5 * shipped >= plan:
            rate = reduced
        else:
            rate = regular
        expected = (start + x) * rate + (handling if start + x < 48 else 0)
        actual = literal(tree, x)
        assert actual == expected, (seed, n, x)
        total += actual
    return total


def check():
    sizes = (*range(16), 21, 22, 29, 31, 32, 47, 48, 63, 64, 82, 100, 127)
    seeds = range(12)
    variants = set()
    for seed in seeds:
        for n in sizes:
            tree = checked(seed, n)
            if n == 0:
                variants.add(tree)
            result = direct(n, tree)
            assert type(result) is int
            assert result == point_total(seed, n, tree), (seed, n)
        point_total(seed, 10**15, checked(seed, 10**15), sample_only=True)
    assert len(variants) > 1
    print("Checked", len(sizes) * len(seeds), "small invoices and", len(seeds), "large schedules")


if __name__ == "__main__":
    check()
