"""Independent checks for exact tree statistics."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def exhaustive(tables, edges, group):
    counts = {}
    totals = {}
    for pick in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if pick[parent][a] != pick[child][b]:
                break
        else:
            label = pick[0][group]
            counts[label] = counts.get(label, 0) + 1
            totals[label] = totals.get(label, 0) + prod(row[0] for row in pick)
    return tuple((v, counts[v], totals[v]) for v in sorted(counts))


def verify(tables, edges, group, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
    assert result == expected, (result, expected)


def examples():
    single = ((4, 1, -8, HIGH), (4, 1, -8, HIGH), (-8, 1, -8, HIGH),
              (0, 0, 7, LOW), (-3, -2, -1, 9))
    verify((single,), (), 2, ((-8, 3, 0), (-1, 1, -3), (7, 1, 0)))
    verify(((),), (), 1, ())
    verify((single, ()), ((0, 2, 3),), 2, ())
    verify((single, single), ((0, 1, 3),), 1, ())

    tables = (
        ((2, LOW, 7, HIGH), (-1, LOW, 7, HIGH), (0, LOW, 8, HIGH), (-7, HIGH, 7, LOW)),
        ((3, HIGH, LOW, 0), (-3, HIGH, LOW, 0), (5, LOW, HIGH, 0)),
        ((4, 0, 0, LOW), (4, 0, 0, LOW), (2, 0, 0, HIGH)),
        ((-1, 7, 0, 0), (2, 8, 0, 0)),
        ((5, HIGH, 1, 2), (-1, HIGH, 2, 3), (3, LOW, 0, 0)),
    )
    edges = ((0, 1, 2), (0, 1, 3), (0, 2, 1), (1, 1, 1))
    verify(tables, edges, 3, ((LOW, 1, 210), (HIGH, 24, 0)))
    verify(tables, edges, 1)
    verify(tables, edges, 2)

    # Labels alternate between two values and recur along the path.
    step = ((-2, 1, 2, 1), (3, 2, 1, 2))
    verify((step,) * 7, tuple((i, 2, 1) for i in range(6)), 1)

    # Distinct unused keys hide repeated combinations of weight and live keys.
    rows = tuple((i % 5 - 2, i % 4, i, i % 3) for i in range(512))
    leaf = ((3, 1, 0, 0), (-2, 1, 1, 0), (0, 2, 2, 0), (2, 0, 0, 0))
    verify((rows,), (), 3)
    verify((rows, leaf), ((0, 1, 1),), 3)
    verify((leaf, rows, leaf), ((0, 2, 3), (1, 1, 1)), 1)
    verify((rows, leaf, leaf), ((0, 1, 1), (0, 2, 2)), 3)

    # Same join keys with distinct signed weights. The smaller map comes last.
    variable = tuple((i - 150, i % 3, 2 * (i % 2) - 1, (i // 2) % 3)
                     for i in range(301))
    rare = ((1, -1, LOW, HIGH), (3, -1, 99, 77))
    verify((variable, leaf), ((0, 1, 1),), 3)
    verify((variable, leaf, rare), ((0, 1, 1), (0, 2, 1)), 3)

    # Neither a repetitive prefix nor a unique prefix determines the tail.
    unique = tuple((i, i, i + 1, -i) for i in range(256))
    repeated = ((-3, 0, 1, HIGH),) * 256
    verify((unique + repeated, leaf), ((0, 1, 1),), 3)
    verify((repeated + unique, leaf), ((0, 1, 1),), 3)
    verify((unique, leaf), ((0, 1, 1),), 3)


def seeded():
    for seed in range(300):
        rng = Random(seed)
        size = rng.randrange(1, 7)
        keys = ((0,), (-1, 1), (LOW, -1, 0, HIGH))[seed % 3]
        weights = (LOW, -5, -1, 0, 0, 1, 4, HIGH)
        edges = tuple((rng.randrange(i), rng.randrange(1, 4), rng.randrange(1, 4))
                      for i in range(1, size))

        def table():
            rows = tuple((rng.choice(weights), *(rng.choice(keys) for _ in range(3)))
                         for _ in range(rng.randrange(1, 4)))
            if rng.randrange(4) == 0:
                rows += rows[:1]
            return rows

        tables = tuple(table() for _ in range(size))
        try:
            verify(tables, edges, rng.randrange(1, 4))
        except AssertionError as exc:
            raise AssertionError(f"seed {seed}") from exc


def fanout():
    # Every combination matches. The count alone needs 109 bits.
    weights = (LOW,) + (HIGH,) * 11
    tables = tuple(((w, -1, -1, -1),) * 512 for w in weights)
    edges = tuple((0, 1 + i % 3, 3 - i % 3) for i in range(11))
    count = 512 ** 12
    verify(tables, edges, 1, ((-1, count, count * LOW * HIGH ** 11),))


if __name__ == "__main__":
    examples()
    seeded()
    fanout()
    print("Examples, 300 exhaustive comparisons and exact fanout passed")
