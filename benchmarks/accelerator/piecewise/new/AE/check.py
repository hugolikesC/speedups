"""Verify the revenue schema, small totals and large-window daily receipts."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _terms, direct, generate


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(tree, conditions):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 0, 1, 1
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert op in REL and left != right
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        conditions.append((op, a, b, c))
    else:
        op, left, right = tree
        assert op in OPS
    dl, hl, nl = shape(left, conditions)
    dr, hr, nr = shape(right, conditions)
    deg = dl + dr if tree[0] == "*" else max(dl, dr)
    return deg, max(hl, hr) + 1, nl + nr + 1


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        return literal(yes if REL[relation](a*x*x + b*x + c, 0) else no, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and generate(seed, n) == args
    length, tree = args
    assert type(length) is int and length == n and 0 <= length <= 10**15
    conditions = []
    degree, depth, count = shape(tree, conditions)
    assert degree <= 8 and depth <= 24 and count <= 95
    assert len(conditions) == len(set(conditions)) == 3
    assert any(a != 0 for _, a, _, _ in conditions)
    return tree


def check_large(seed):
    n = 10**15
    tree = checked(seed, n)
    start, gain, bays, first, last, event, regular, launch_days, credit = _terms(tree)
    assert 0 < start < bays and gain > 0 and event > regular > -credit > 0
    full = (bays - start + gain - 1) // gain
    assert 0 < full < first < last < n - 1 and 0 < launch_days < first
    points = {0, n - 1, (first + last) // 2}
    for day in (full, launch_days, first, last):
        points.update((day - 1, day, day + 1))
    for day in points:
        sold = min(bays, start + day * gain)
        price = event if first <= day <= last else regular
        charge = sold * (price + (credit if day < launch_days else 0))
        assert charge == literal(tree, day), (seed, day)


def main():
    variants = set()
    for seed in range(-12, 12):
        for n in (0, 1, 2, 7, 11, 16, 21, 28, 43, 83, 150, 250):
            tree = checked(seed, n)
            expected = sum(literal(tree, x) for x in range(n))
            got = direct(n, tree)
            assert type(got) is int and got == expected, (seed, n, got, expected)
            if n == 43:
                variants.add(tree)
        check_large(seed)
    assert len(variants) > 1
    print("Passed 288 literal totals and boundary samples on 24 large windows.")


if __name__ == "__main__":
    main()
