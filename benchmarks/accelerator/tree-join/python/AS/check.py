"""Exhaustive comparisons on tiny trees and closed forms for large products."""

import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def exhaustive(tables, edges, group):
    answer = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[i][b] for i, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = answer.get(label, (0, 0))
            answer[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *answer[label]) for label in sorted(answer))


def compare(tables, edges, group, expected=None):
    reference = exhaustive(tables, edges, group)
    if expected is not None:
        assert reference == expected, (reference, expected)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
    assert result == reference, (tables, edges, group, result, reference)


def examples():
    root = (
        (0, 1, 1, HIGH), (LOW, 2, 3, -4), (5, 0, 0, -4), (5, 0, 0, -4),
        (-7, 1, 2, HIGH), (7, 2, 1, HIGH), (3, 9, 9, LOW),
    )
    compare((root,), (), 3, ((LOW, 1, 3), (-4, 3, LOW + 10), (HIGH, 3, 0)))
    compare(((),), (), 1, ())
    compare((root, ()), ((0, 3, 2),), 1, ())
    odds = ((2, 1, 0, 0), (3, 3, 0, 0))
    for keys in ((7, 8), (2,), (0, 2, 4)):
        other = tuple((1, k, 0, 0) for k in keys)
        compare((odds, other), ((0, 1, 1),), 2, ())

    # Both conditions are possible separately, but never on the same row.
    split = ((2, 4, 0, 9), (1, 0, 4, 9))
    four = ((1, 4, 3, -1),)
    compare((split, four, four), ((0, 1, 1), (0, 2, 1)), 3, ())

    # An independent component can have positive count and zero total.
    labels = ((2, 2, -1, 0), (3, 2, -2, 0))
    cancel = ((4, 2, 0, 0), (-4, 2, 99, 1))
    compare((labels, cancel), ((0, 1, 1),), 2, ((-2, 2, 0), (-1, 2, 0)))

    # Equalities crossing two levels force key 5, leaving a detached branch.
    tables = (
        ((2, 5, 1, -1), (-3, 5, 2, 4), (100, 4, 1, 9)),
        ((1, 5, 7, 0), (2, 5, 8, 0), (-2, 3, 9, 0)),
        ((-1, 0, 5, 0), (4, 0, 5, 0)),
        ((3, 7, 0, 0), (5, 7, 0, 0), (-2, 8, 0, 0)),
        ((-1, 0, 1, 0), (2, 0, 2, 0)),
        ((12, 0, 0, 5), (5, 0, 0, 6)),
    )
    edges = ((0, 1, 1), (0, 1, 2), (1, 2, 1), (0, 2, 2), (1, 1, 3))
    compare(tables, edges, 3, ((-1, 6, -288), (4, 6, -864)))

    # A detached component still has two independent child keys to resolve.
    tables = (
        ((2, 0, 0, 10), (3, 0, 1, 11)),
        ((3, 0, 1, 3), (-1, 0, 2, 4), (1, 0, 2, 3)),
        ((2, 1, 0, 0), (3, 2, 0, 0)),
        ((4, 3, 0, 0), (5, 4, 0, 0), (6, 4, 0, 0)),
    )
    edges = ((0, 1, 1), (1, 2, 1), (1, 3, 1))
    compare(tables, edges, 3, ((10, 4, 6), (11, 4, 9)))

    # Two children share the label. Both other columns are also live.
    tables = (
        ((2, 7, -3, 8), (-2, 7, -3, 8), (0, 7, -3, 8), (4, 9, 1, -2)),
        ((1, 0, 7, 0), (3, 0, 7, 1), (2, 0, 9, 0)),
        ((1, 0, 0, 7), (-1, 0, 0, 9)),
        ((5, -3, 1, 2), (-4, 1, 0, 0)),
        ((2, 8, 1, 0), (-2, -2, 1, 0)),
    )
    edges = ((0, 1, 2), (0, 1, 3), (0, 2, 1), (0, 3, 1))
    compare(tables, edges, 1, ((7, 6, 0), (9, 1, -64)))
    compare(tables, edges, 3, ((-2, 1, -64), (8, 6, 0)))

    # Values alternate around a cycle even though the join tree is a chain.
    switch = ((2, 0, 1, 0), (-3, 1, 0, 1), (-3, 1, 0, 1))
    chain = tuple((i, 2, 1) for i in range(6))
    compare((switch,) * 7, chain, 1, ((0, 8, -3456), (1, 16, 10368)))
    fixed = ((1, 0, 0, 0), (-2, 1, 1, 1))
    compare((fixed,) * 7, chain, 1, ((0, 1, 1), (1, 1, -128)))


def tiny(seed):
    rng = Random(seed)
    keys = (LOW, -2, -1, 0, 1, HIGH) if seed % 3 else (0, 1)
    weights = (LOW, -3, -1, 0, 1, 2, HIGH)

    def draw():
        return (rng.choice(weights), *(rng.choice(keys) for _ in range(3)))

    tables, edges = [], []
    for i in range(rng.randrange(1, 7)):
        anchor = draw()
        if i:
            p = rng.randrange(i)
            a, b = rng.randrange(1, 4), rng.randrange(1, 4)
            edges.append((p, a, b))
            if seed % 2:
                anchor = anchor[:b] + (tables[p][0][a],) + anchor[b + 1:]
        rows = [anchor]
        for _ in range(rng.randrange(4)):
            if rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(draw())
        tables.append(tuple(rows))
    return tuple(tables), tuple(edges), rng.randrange(1, 4)


def fanout():
    # Each label has 128 choices independently in each of twelve tables.
    table = (
        ((LOW, LOW, 7, 9),) * 128
        + ((HIGH, HIGH, 7, 9),) * 128
        + ((-1, 0, 7, 9), (1, 0, 7, 9)) * 64
    )
    edges = ((0, 1, 1),) * 11
    count = 128 ** 12
    assert solve((table,) * 12, edges, 1) == (
        (LOW, count, (128 * LOW) ** 12),
        (0, count, 0),
        (HIGH, count, (128 * HIGH) ** 12),
    )


if __name__ == "__main__":
    examples()
    for seed in range(400):
        compare(*tiny(seed))
    fanout()
    print("Passed hand examples, 400 seeded trees and exact fanout")
