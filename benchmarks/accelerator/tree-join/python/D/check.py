"""Tiny exhaustive comparisons and a closed-form large result."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

LOW, HIGH = -(2**31), 2**31 - 1


def exhaustive(tables, edges, group):
    matches = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = choice[0][group]
            matches.setdefault(label, []).append(prod(row[0] for row in choice))
    return tuple((k, len(ws), sum(ws)) for k, ws in sorted(matches.items()))


def compare(tables, edges, group, expected=None):
    reference = exhaustive(tables, edges, group)
    if expected is not None:
        assert reference == expected
    result = solve(tables, edges, group)
    assert type(result) is tuple
    assert all(type(t) is tuple and all(type(x) is int for x in t) for t in result)
    assert result == reference, (tables, edges, group, result, reference)


def examples():
    compare(((),), (), 1, ())
    single = ((-3, 0, 0, HIGH), (4, 2, 3, LOW), (3, 1, 0, HIGH),
              (0, 2, 2, -1), (4, 2, 3, LOW))
    compare((single,), (), 3, ((LOW, 2, 8), (-1, 1, 0), (HIGH, 2, 0)))

    # Two siblings share a column. A grandchild rules out one sibling row.
    root = ((2, 7, 0, 9), (-1, 7, 0, -2), (0, 8, 0, 5), (1, 9, 0, 4))
    left = ((3, 10, 7, 0), (3, 10, 7, 0), (1, 11, 7, 0), (-2, 12, 8, 0))
    right = ((5, 7, 0, 0), (-1, 7, 0, 0), (4, 8, 0, 0))
    bottom = ((-2, 0, 0, 10), (4, 0, 0, 12))
    edges = ((0, 1, 2), (0, 1, 1), (1, 1, 3))
    compare((root, left, right, bottom), edges, 3, ((-2, 4, 48), (5, 1, 0), (9, 4, -96)))
    compare((root, left, right, ()), edges, 3, ())
    compare((root, left, right, ((2, 0, 0, 13),)), edges, 3, ())

    # A child with cancelling weights still participates in a match.
    cancelling = ((4, 7, 0, 0), (-4, 7, 0, 0))
    compare((root, cancelling), ((0, 1, 1),), 1, ((7, 4, 0),))
    compare((root, cancelling, right[2:]), ((0, 1, 1), (0, 1, 1)), 1, ())

    # Join values cycle from LOW to HIGH and back along distinct tables.
    chain = (((-2, LOW, HIGH, 0),), ((4, HIGH, LOW, 0),),
             ((-3, LOW, HIGH, 0),), ((7, HIGH, LOW, 0),))
    compare(chain, ((0, 1, 2), (1, 1, 2), (2, 1, 2)), 1, ((LOW, 1, 168),))


def seeded():
    for seed in range(320):
        rng = Random(seed)
        n = rng.randrange(1, 7)
        edges = tuple((rng.randrange(c), rng.randint(1, 3), rng.randint(1, 3))
                      for c in range(1, n))
        keys = rng.choice(((-1, 0, 1), (LOW, HIGH), (0, 0, 2, 3)))
        anchor = rng.choice(keys)
        tables = []
        for _ in range(n):
            rows = []
            for j in range(rng.randint(1, 3)):
                weight = rng.choice((LOW, -3, -1, 0, 1, 2, HIGH))
                if j == 0 and seed % 2 == 0:
                    rows.append((weight, anchor, anchor, anchor))
                elif rows and rng.randrange(5) == 0:
                    rows.append(rows[0])
                else:
                    rows.append((weight,) + tuple(rng.choice(keys) for _ in range(3)))
            tables.append(tuple(rows))
        if seed % 17 == 0:
            tables[rng.randrange(n)] = ()
        compare(tuple(tables), edges, rng.randint(1, 3))


def huge_fanout():
    # All 256 choices at every table match independently.
    root = ((HIGH, 7, 7, 7),) * 256
    child = ((LOW, 7, 7, 7),) * 256
    tables = (root,) + (child,) * 11
    count = 256**12
    expected = ((7, count, count * HIGH * LOW**11),)
    for parents in ((0,) * 11, tuple(range(11))):
        edges = tuple((p, 1, 2) for p in parents)
        assert solve(tables, edges, 3) == expected


if __name__ == "__main__":
    examples()
    seeded()
    huge_fanout()
    print("Passed hand examples, 320 seeded comparisons and two large exact results")
