"""Tiny exhaustive checks and closed-form checks of large join cardinalities."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

LO = -(1 << 31)
HI = (1 << 31) - 1


def exhaustive(tables, edges, group):
    counts = {}
    totals = {}
    for choice in product(*tables):
        if any(choice[p][a] != choice[c][b]
               for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = choice[0][group]
        weight = 1
        for row in choice:
            weight *= row[0]
        counts[label] = counts.get(label, 0) + 1
        totals[label] = totals.get(label, 0) + weight
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def verify(tables, edges, group, expected):
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for triple in result:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(x) is int for x in triple)
    assert result == expected, (tables, edges, group, expected, result)


def examples():
    root = ((HI, 1, LO, 9), (HI, 1, LO, 9), (0, 4, HI, 9),
            (-2, 0, -1, 5), (2, 0, -1, 5))
    verify((root,), (), 2, ((LO, 2, 2 * HI), (-1, 2, 0), (HI, 1, 0)))
    verify(((),), (), 1, ())
    verify((root, ()), ((0, 3, 2),), 1, ())
    verify((root, ((3, 4, 0, 7),)), ((0, 3, 3),), 1, ())

    # Two siblings share a column, a third uses another, and one uses the label.
    # A grandchild excludes every root row whose second key is 7.
    tables = (
        ((2, 5, -1, 10), (-3, 5, -1, 11), (7, -9, 7, 11),
         (0, 6, -1, 10), (1, 5, 7, 11)),
        ((3, -1, 12, 20), (-1, -1, 12, 20), (1, 7, 13, 33), (1, 8, 12, 20)),
        ((4, 0, -1, 0), (4, 0, -1, 0), (7, 0, 7, 0)),
        ((-1, 0, 0, 10), (2, 0, 0, 11)),
        ((5, 0, 5, 0), (7, 0, 6, 0)),
        ((-7, 0, 0, 20),),
    )
    edges = ((0, 2, 1), (0, 2, 2), (0, 3, 3), (0, 1, 2), (1, 3, 3))
    verify(tables, edges, 1, ((5, 8, 4480), (6, 4, 0)))

    # Alternating values revisit the same keys at different tree depths.
    swap = ((2, -2, 7, 0), (-3, 7, -2, 0))
    chain = ((0, 1, 2), (1, 1, 2), (2, 1, 2))
    verify((swap,) * 4, chain, 2, ((-2, 1, 36), (7, 1, 36)))

    # Equal incoming and outgoing keys. A zero-sum child still has two matches.
    cancel = ((HI, LO, 1, 2), (-HI, LO, 2, 1))
    verify((cancel,) * 4, ((0, 1, 1), (0, 1, 1), (2, 1, 1)), 1,
           ((LO, 16, 0),))


def tiny(seed):
    rng = Random(seed)
    keys = (LO, -1, 0, 1, HI) if seed % 3 else (0, 1)
    weights = (LO, HI, -3, -1, 0, 1, 2)
    tables, edges = [], []
    for child in range(rng.randint(1, 6)):
        if child:
            p, a, b = rng.randrange(child), rng.randint(1, 3), rng.randint(1, 3)
            edges.append((p, a, b))
        rows = []
        for j in range(rng.randint(1, 3)):
            if j and not rng.randrange(4):
                rows.append(rows[0])
                continue
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            if child and j == 0 and seed % 2 == 0:
                row[b] = tables[p][0][a]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    return tuple(tables), tuple(edges), rng.randint(1, 3)


def fanout():
    # All 64 choices match in every table. No enumeration here.
    tables = tuple(((LO if i == 0 else HI, -4, -4, -4),) * 64 for i in range(12))
    count = 1 << 72
    expected = ((-4, count, count * LO * HI ** 11),)
    verify(tables, ((0, 1, 1),) * 11, 1, expected)
    branches = tuple(((i - 1) // 3, 1 + i % 3, 1 + (i + 1) % 3)
                     for i in range(1, 12))
    verify(tables, branches, 2, expected)


def main():
    examples()
    for seed in range(320):
        args = tiny(seed)
        verify(*args, exhaustive(*args))
    fanout()
    print("Passed examples, 320 seeded exhaustive comparisons and two large joins.")


if __name__ == "__main__":
    main()
