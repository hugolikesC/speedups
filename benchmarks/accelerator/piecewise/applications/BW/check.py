"""Check exact totals and individual storage transitions."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def validate(tree, conditions):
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
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        conditions.append(tree)
    else:
        op, left, right = tree
        assert op in OPS
    ls, lh, ld = validate(left, conditions)
    rs, rh, rd = validate(right, conditions)
    degree = ld + rd if tree[0] == "*" else max(ld, rd)
    return ls + rs + 1, max(lh, rh) + 1, degree


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        match = REL[op](a * x * x + b * x + c, 0)
        return literal(yes if match else no, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    days, tree = result
    assert type(days) is int and days == n
    conditions = []
    nodes, depth, degree = validate(tree, conditions)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(conditions) == len(set(conditions)) <= 6
    assert any(test[2] for test in conditions)
    return tree


def large_check(seed, n):
    tree = checked(seed, n)
    _, _, (_, count, (_, mean, _)) = tree
    _, initial, (_, half, _) = count[2]

    def events(day):
        # Pair the first and last batch sizes in the arithmetic progression.
        last = initial + day * (2 * half)
        return (day + 1) * (initial + last) // 2

    points = {0, 1, n - 2, n - 1}
    for boundary in (n // 3, 2 * n // 3):
        points.update((boundary - 1, boundary, boundary + 1))
    cuts = []
    for bits in (32, 64):
        lo, hi = 0, n
        while lo < hi:
            day = (lo + hi) // 2
            if (mean * events(day)).bit_length() > bits:
                hi = day
            else:
                lo = day + 1
        assert 0 < lo < n - 1
        cuts.append(lo)
        points.update((lo - 1, lo, lo + 1))
    widths = set()
    for day in points:
        entries = events(day)
        payload = entries * mean
        bits = payload.bit_length()
        assert bits <= 128
        width = 4 if bits <= 32 else 8 if bits <= 64 else 16
        widths.add(width)
        expected = payload + entries * width
        if n // 3 <= day <= 2 * n // 3:
            expected *= 2
        assert literal(tree, day) == expected, (seed, n, day)
    assert widths == {4, 8, 16}
    return cuts[0]


def check():
    small = 0
    variants = set()
    for seed in range(10):
        edge = large_check(seed, 10**15)
        assert large_check(seed, 10**15 - 1) == edge
        variants.add(checked(seed, 1))
        sizes = set(range(23)) | {30, 40, 64, 100, 150}
        # Place the first width change near the end and both copy changes.
        for center in (edge, edge * 3 // 2, edge * 3):
            sizes.update(range(center - 2, center + 3))
        for n in sorted(sizes):
            expr = checked(seed, n)
            actual = direct(n, expr)
            expected = sum(literal(expr, day) for day in range(n))
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)
            small += 1
    assert small >= 200 and len(variants) > 1
    print("Verified", small, "small totals and 20 large schedules")


if __name__ == "__main__":
    check()
