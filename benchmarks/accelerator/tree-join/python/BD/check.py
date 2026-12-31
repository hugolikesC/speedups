"""Independent checks for exact group statistics."""

import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


MIN, MAX = -(1 << 31), (1 << 31) - 1


def exhaustive(tables, edges, group):
    counts = {}
    weights = {}
    for chosen in product(*tables):
        if all(chosen[p][a] == chosen[c][b]
               for c, (p, a, b) in enumerate(edges, 1)):
            label = chosen[0][group]
            counts[label] = counts.get(label, 0) + 1
            weights[label] = weights.get(label, 0) + prod(r[0] for r in chosen)
    return tuple(sorted((k, counts[k], weights[k]) for k in counts))


def verify(tables, edges, group, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    for item in actual:
        assert type(item) is tuple and len(item) == 3
        assert all(type(v) is int for v in item)
    assert actual == expected, (tables, edges, group, actual, expected)


def examples():
    root = ((4, 1, MAX, 0), (0, 1, MIN, 0), (4, 1, MAX, 0),
            (-3, 1, -1, 0), (3, 1, -1, 0))
    verify((root,), (), 2, ((MIN, 1, 0), (-1, 2, 0), (MAX, 2, 8)))
    verify(((),), (), 1, ())
    verify((root, ()), ((0, 1, 1),), 3, ())
    verify((root, ((1, 0, 1, 0),)), ((0, 1, 1),), 2, ())

    # The joins reuse one column twice, with an additional branch below it.
    tables = (
        ((2, 7, 2, -1), (2, 7, 2, -1), (3, 8, 5, -2), (-1, 9, 2, 4)),
        ((4, 11, 7, 1), (-4, 11, 7, 1), (9, 13, 8, 0)),
        ((5, 7, 0, 0), (6, 7, 0, 0), (-2, 8, 0, 0)),
        ((-1, 0, 0, 2), (3, 0, 0, 5), (3, 0, 0, 5)),
        ((2, 11, 0, 0), (1, 13, 0, 0)),
    )
    edges = ((0, 1, 2), (0, 1, 1), (0, 2, 3), (1, 1, 1))
    verify(tables, edges, 3, ((-2, 2, -324), (-1, 8, 0)))
    verify(tables, edges, 1)

    cycle = ((1, 0, 1, 2), (2, 1, 2, 0), (-1, 2, 0, 1))
    chain = tuple((i, 2, 1) for i in range(5))
    verify((cycle,) * 6, chain, 1, ((0, 1, 4), (1, 1, 4), (2, 1, 4)))

    # Only an unsampled parent row matches the rare child.
    parent = tuple((i - 50, i, i % 2, i % 3) for i in range(160))
    rare = ((2, 11, 0, 0), (1, 201, 0, 0))
    both = ((-1, 0, 0, 0), (2, 1, 0, 0))
    edges = ((0, 1, 1), (0, 1, 1), (0, 2, 1))
    verify((parent, rare, rare, both), edges, 3, ((2, 1, -312),))
    verify((parent, rare, both, both), edges, 3, ())

    # The sample sees only -1. The other requested keys still need probing.
    parent = ((4, -1, 0, 7), (-3, 1, 0, 8), (100, 101, 0, 7), (5, 3, 0, 0)) * 32
    left = tuple((j, j, 0, 0) for j in range(-9, 16)) + ((2, -1, 0, 0),)
    right = tuple((j + 1, 0, j, 0) for j in range(-9, 16))
    verify((parent, left, right), ((0, 1, 1), (0, 1, 2)), 3,
           ((0, 32, 1920), (7, 64, 0), (8, 32, -192)))


def large_products():
    # The expected values follow from independent choices at each table.
    block = ((MIN, -1, -1, -1),) * 256
    tables = (block,) * 12
    edges = tuple((0, 1 + i % 3, 1 + i % 3) for i in range(11))
    verify(tables, edges, 1, ((-1, 256 ** 12, (256 * MIN) ** 12),))
    cancel = ((MAX, -1, -1, -1), (-MAX, -1, -1, -1)) * 128
    verify(tables[:-1] + (cancel,), edges, 1, ((-1, 256 ** 12, 0),))


def seeded(seed):
    rng = Random(seed)
    keys = (MIN, -2, -1, 0, 0, 1, 2, MAX)
    weights = (MIN, -3, -1, 0, 1, 4, MAX)
    anchor = rng.choice(keys)
    tables = []
    for _ in range(rng.randrange(1, 7)):
        rows = []
        if seed % 2 == 0:
            rows.append((rng.choice(weights), anchor, anchor, anchor))
        for _ in range(rng.randrange(4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append((rng.choice(weights), rng.choice(keys),
                             rng.choice(keys), rng.choice(keys)))
        tables.append(tuple(rows))
    edges = tuple((rng.randrange(i), rng.randrange(1, 4), rng.randrange(1, 4))
                  for i in range(1, len(tables)))
    verify(tuple(tables), edges, rng.randrange(1, 4))


def sampled_branch(seed):
    rng = Random(seed)
    rows = tuple((rng.randrange(-5, 6), rng.randrange(4), rng.randrange(6),
                  rng.randrange(3)) for _ in range(128 + seed))
    children = tuple(
        tuple((rng.randrange(-5, 6), rng.randrange(4), 0, 0) for _ in range(2))
        for _ in range(3)
    )
    verify((rows,) + children, ((0, 1, 1), (0, 2, 1), (0, 3, 1)), 1 + seed % 3)


if __name__ == "__main__":
    examples()
    large_products()
    for seed in range(400):
        seeded(seed)
    for seed in range(18):
        sampled_branch(seed)
    print("Examples, large products and 418 seeded comparisons passed")
