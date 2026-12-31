"""Exhaustive tests on small inputs and closed forms for large fanouts."""

import random
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

LOW, HIGH = -(1 << 31), (1 << 31) - 1


def enumerate_rows(tables, edges, group):
    result = {}
    for chosen in product(*tables):
        if any(chosen[p][a] != chosen[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = chosen[0][group]
        weight = 1
        for row in chosen:
            weight *= row[0]
        count, total = result.get(label, (0, 0))
        result[label] = count + 1, total + weight
    return tuple(sorted((k, n, w) for k, (n, w) in result.items()))


def verify(tables, edges, group, expected=None):
    if expected is None:
        expected = enumerate_rows(tables, edges, group)
    answer = solve(tables, edges, group)
    assert type(answer) is tuple
    for row in answer:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row) and row[1] > 0
    assert answer == expected, (answer, expected)


def examples():
    verify(((),), (), 1, ())
    one = ((-3, -5, 7, 9),) * 2 + ((6, -5, 0, 0), (0, 2, 0, 0), (LOW, HIGH, 7, 9))
    verify((one,), (), 1, ((-5, 3, 0), (2, 1, 0), (HIGH, 1, LOW)))
    a, b = ((-4, 1, 1, 1),), ((3, 2, 2, 2),)
    verify((a, b), ((0, 1, 1),), 2, ())
    verify((a, (), b), ((0, 1, 1), (1, 2, 2)), 3, ())
    verify((a + b, a, b), ((0, 2, 1), (0, 2, 3)), 1, ())

    # Two siblings need the same root column. The first also has a child.
    root = ((2, 0, 5, 9), (-3, 0, 5, 9), (4, -1, 8, 9))
    left = ((1, 5, 7, 0), (2, 5, 7, 0), (-1, 8, 7, 0))
    right = ((3, 5, 1, 0), (-3, 5, 2, 0), (7, 8, 3, 0))
    leaf = ((-2, 7, 0, 0),)
    edges = ((0, 2, 1), (0, 2, 1), (1, 2, 1))
    verify((root, left, right, leaf), edges, 1, ((-1, 1, 56), (0, 8, 0)))

    # A cycle in the key values is legal even though table edges form a tree.
    flip = ((-2, 1, 2, 1), (5, 2, 1, 1))
    verify((flip,) * 4, ((0, 2, 1), (1, 2, 1), (2, 2, 1)), 1,
           ((1, 1, 100), (2, 1, 100)))
    equal = ((-2, 5, 5, 5), (3, 5, 5, 5))
    verify((equal,) * 4, ((0, 1, 1), (1, 1, 2), (2, 2, 1)), 1, ((5, 16, 1),))
    verify((root, ((0, 9, 0, 0),) * 2), ((0, 3, 1),), 1,
           ((-1, 2, 0), (0, 4, 0)))

    # Repeated projected signatures give way to distinct weights. The last
    # column is a unique payload, irrelevant to the matching rules.
    mixed = tuple((i % 3 - 1 if i < 64 else i, i % 5, i % 2, i) for i in range(256))
    verify((mixed, ((3, 0, 0, 0), (-1, 1, 0, 0))), ((0, 2, 1),), 1)

    # Both other join columns matter, and the grouping column also filters.
    # A single different weight escapes the cheap probes for a constant table.
    full = tuple((3 if i != 37 else -7, i % 4, i % 3, i % 2) for i in range(160))
    gate = ((2, 3, 0, 0), (-2, 3, 0, 0), (5, 1, 0, 0))
    odd = ((-4, 0, 0, 1),)
    joins = ((0, 3, 3), (0, 2, 2), (0, 1, 1))
    verify((full, odd, a + b, gate), joins, 1)
    verify((full, odd, a + b, gate), joins, 2)
    verify((((0, 1, 1, 1),), odd, a + b, gate), joins, 1)


def fanout():
    edges = tuple(((i - 1) // 2, 1 + i % 3, 1 + (i + 1) % 3) for i in range(1, 12))
    fixed = tuple(((LOW if i % 2 else HIGH, -1, -1, -1),) * 257 for i in range(12))
    verify(fixed, edges, 1, ((-1, 257 ** 12, 257 ** 12 * (LOW * HIGH) ** 6),))

    base = ((HIGH, 7, 7, 7), (LOW, 7, 7, 7), (HIGH, 7, 7, 7)) * 113
    verify((base,) * 12, edges, 1, ((7, 339 ** 12, (113 * (2 * HIGH + LOW)) ** 12),))


def differential():
    weights = (LOW, -3, -1, 0, 1, 2, HIGH)
    for seed in range(300):
        rng = random.Random(seed)
        size = rng.randrange(1, 7)
        labels = (LOW, -1, 0, 1, HIGH) if seed % 3 == 0 else (-1, 0, 1)
        anchor = rng.choice(labels)
        tables = []
        edges = []
        for i in range(size):
            if i:
                edges.append((rng.randrange(i), rng.randrange(1, 4), rng.randrange(1, 4)))
            rows = []
            constant = rng.choice(weights)
            for j in range(rng.randrange(1, 5)):
                if j and rng.randrange(5) == 0:
                    rows.append(rng.choice(rows))
                    continue
                keys = (anchor,) * 3 if j == 0 and seed % 2 else tuple(
                    rng.choice(labels) for _ in range(3)
                )
                w = constant if seed % 5 == 0 or i % 3 == 1 else rng.choice(weights)
                rows.append((w, *keys))
            tables.append(tuple(rows))
        for group in (1, 2, 3):
            verify(tuple(tables), tuple(edges), group)


if __name__ == "__main__":
    examples()
    fanout()
    differential()
    print("Hand cases, large fanouts and 300 seeded trees passed.")
