"""Verify each sum by exact sign bounds and polynomial differences."""

import operator
import sys
from math import comb, isqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
CMP = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">": operator.gt, ">=": operator.ge}


def inspect(tree, conditions):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and tree and type(tree[0]) is str
    op = tree[0]
    if op == "if":
        assert len(tree) == 7 and type(tree[1]) is str and tree[1] in CMP
        assert all(type(v) is int and abs(v) <= 10**30 for v in tree[2:5])
        conditions.append(tree[1:5])
    else:
        assert op in OPS and len(tree) == 3
    lsize, lh, ld = inspect(tree[-2], conditions)
    rsize, rh, rd = inspect(tree[-1], conditions)
    return 1 + lsize + rsize, 1 + max(lh, rh), ld + rd if op == "*" else max(ld, rd)


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return literal(yes if CMP[op]((a * x + b) * x + c, 0) else no, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def uniform(test, lo, hi):
    # Closed interval. Integer extrema occur at endpoints or near the vertex.
    relation, a, b, c = test
    points = [lo, hi]
    if a:
        v = -b // (2 * a)
        points.extend(p for p in (v, v + 1) if lo <= p <= hi)
    values = [(a * x + b) * x + c for x in points]
    low, high = min(values), max(values)
    if low <= 0 <= high:
        values.append(0)
    return len({CMP[relation](y, 0) for y in values}) == 1


def independent_sum(n, tree, conditions, degree):
    total = 0
    pending = [(0, n)]
    visited = 0
    while pending:
        lo, end = pending.pop()
        visited += 1
        assert visited < 4096
        length = end - lo
        if length <= 9:
            total += sum(literal(tree, x) for x in range(lo, end))
        elif all(uniform(test, lo, end - 1) for test in conditions):
            # Sum the Newton forward polynomial on this constant branch.
            row = [literal(tree, lo + j) for j in range(degree + 1)]
            for order in range(degree + 1):
                total += row[0] * comb(length, order + 1)
                row = [b - a for a, b in zip(row, row[1:])]
        else:
            mid = (lo + end) // 2
            pending.extend(((lo, mid), (mid, end)))
    return total


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels = set()
    operations = set()
    long_cases = 0
    multi = short = False
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, n, tree, expected = case
        assert type(label) is str and 1 <= len(label) <= 12
        assert label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        long_cases += n >= 10**15 - 10
        short |= n <= 1
        conditions = []
        nodes, depth, degree = inspect(tree, conditions)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        multi |= len(conditions) > 1
        assert any(a for _, a, _, _ in conditions)
        for relation, a, b, c in conditions:
            operations.add(relation)
            if a:
                # Confirm the intended geometry without using roots in the sum.
                disc = b * b - 4 * a * c
                width = isqrt(disc)
                assert width**2 == disc and 0 < width < 2 * abs(a)
                roots = [(-b + sign * width) for sign in (-1, 1)]
                assert sum(v % (2 * a) == 0 for v in roots) == 1
        actual = independent_sum(n, tree, conditions, degree)
        assert actual == expected, (label, actual, expected)
    assert short and multi and long_cases >= 3 and operations == set(CMP)
    print("Verified eight exact totals, all comparison operators and all input bounds.")


if __name__ == "__main__":
    check()
