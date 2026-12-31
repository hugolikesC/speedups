"""Independent Cartesian product oracle and targeted exact arithmetic checks."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def oracle(tables, edges, group):
    counts, totals = {}, {}
    for choice in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if choice[parent][a] != choice[child][b]:
                break
        else:
            label = choice[0][group]
            counts[label] = counts.get(label, 0) + 1
            totals[label] = totals.get(label, 0) + prod(row[0] for row in choice)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def check(tables, edges, group, expected=None):
    if expected is None:
        expected = oracle(tables, edges, group)
    got = solve(tables, edges, group)
    assert type(got) is tuple
    assert all(type(row) is tuple and len(row) == 3 for row in got)
    assert all(type(x) is int for row in got for x in row)
    assert got == expected, (tables, edges, group, got, expected)


def examples():
    rows = ((-3, HIGH, 0, 1), (0, LOW, 4, 8), (-3, HIGH, 0, 1))
    check((rows,), (), 1, ((LOW, 1, 0), (HIGH, 2, -6)))
    check(((),), (), 2, ())
    check((rows, ()), ((0, 2, 3),), 1, ())
    check((rows, ((1, 5, 3, -1),)), ((0, 3, 1),), 1, ())

    # Two children use the same key. A third depends on a different key,
    # a fourth on the group itself, and one grandchild affects the total.
    tables = (
        ((2, 5, 7, -1), (2, 5, 7, -1), (0, 6, 7, 0), (1, 5, 8, 3)),
        ((-3, 5, 11, 0), (1, 5, 12, 0), (9, 6, 11, 0)),
        ((4, 0, 5, 0), (2, 0, 6, 0)),
        ((7, 8, 0, 0), (-2, 7, 0, 0)),
        ((2, 11, 0, 0), (1, 12, 0, 0)),
        ((3, 0, 0, -1), (1, 0, 0, 0), (11, 0, 0, 3)),
    )
    edges = ((0, 1, 1), (0, 1, 2), (0, 2, 1), (1, 2, 1), (0, 3, 3))
    check(tables, edges, 3, ((-1, 4, 480), (0, 1, 0), (3, 2, -1540)))
    check(tables, edges, 1)
    check(tables, edges, 2)

    # Keys cycle back to their starting values. Opposite signs cancel.
    cycle = (
        ((5, 0, 1, 1), (2, 1, 0, 1)),
        ((2, 1, 0, 1), (-2, 1, 0, 1), (4, 0, 1, 1)),
        ((7, 0, 1, 1), (8, 1, 0, 1)),
    )
    check(cycle, ((0, 2, 1), (1, 2, 1)), 1, ((0, 2, 0), (1, 1, 64)))

    # A selective first branch restricts another branch via the root.
    root = tuple((2, i, 2 * i, i % 3) for i in range(19))
    many = tuple((-1, j, -j, 0) for j in range(17))
    parts = (root, ((3, 5, 2, 0),), many, ((4, -10, 0, 0),))
    links = ((0, 1, 1), (0, 2, 1), (2, 2, 1))
    check(parts, links, 3, ((2, 1, -24),))
    check(parts[:-1] + (((4, -12, 0, 0),),), links, 3, ())


def skewed_samples():
    # Sampling alternate rows sees either all hits or all misses even though
    # exactly half the parent rows qualify in both cases.
    root = tuple((i - 9, i, i + 1, i % 3) for i in range(32))
    right = tuple((2, j + 1, 0, 0) for j in range(32))
    for parity in (0, 1):
        left = tuple((-1, j, 0, 0) for j in range(parity, 32, 2))
        tables = (root, left, right)
        edges = ((0, 1, 1), (0, 2, 1))
        expected = oracle(tables, edges, 3)
        check(tables, edges, 3, expected)
        check((root[::-1], right, left), edges[::-1], 3, expected)
        # Late in input order, but a smaller group-key filter than either side.
        check(tables + (((3, 0, 0, 1),),), edges + ((0, 3, 3),), 3)


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 6)
    keys = rng.choice(((0,), (-1, 0, 1), (LOW, 0, HIGH), (0, 1)))
    weights = (LOW, HIGH, -3, -1, 0, 0, 1, 2, 5)
    edges = tuple(
        (rng.randrange(i), rng.randint(1, 3), rng.randint(1, 3))
        for i in range(1, n)
    )
    tables = []
    for i in range(n):
        rows = []
        for j in range(rng.randint(1, 4)):
            if j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            if i and not j and seed % 2 == 0:
                p, a, b = edges[i - 1]
                row[b] = tables[p][0][a]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(n)] = ()
    return tuple(tables), edges, rng.randint(1, 3)


def fanout():
    # All keys agree. Compute the 64**12 contributions algebraically.
    weights = (LOW,) + (HIGH,) * 11
    tables = tuple(((w, -9, -9, -9),) * 64 for w in weights)
    count = 64 ** 12
    expected = ((-9, count, count * LOW * HIGH ** 11),)
    star = tuple((0, i % 3 + 1, 3) for i in range(11))
    check(tables, star, 1, expected)
    check(tables, tuple((i, 1, 1) for i in range(11)), 1, expected)
    cancel = ((3, -9, -9, -9), (-3, -9, -9, -9)) * 32
    check(tables[:-1] + (cancel,), star, 1, ((-9, count, 0),))


if __name__ == "__main__":
    examples()
    skewed_samples()
    for seed in range(384):
        check(*random_case(seed))
    fanout()
    print("Examples, 384 exhaustive comparisons and large fanout checks passed.")
