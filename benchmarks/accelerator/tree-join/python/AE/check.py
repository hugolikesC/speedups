"""Small differential checks and a closed-form test for large counts."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


MIN = -(1 << 31)
MAX = (1 << 31) - 1


def exhaustive(tables, edges, group):
    products = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b]
               for c, (p, a, b) in enumerate(edges, 1)):
            label = choice[0][group]
            products.setdefault(label, []).append(prod(row[0] for row in choice))
    return tuple((key, len(vals), sum(vals)) for key, vals in sorted(products.items()))


def verify(tables, edges, group, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group)
    answer = solve(tables, edges, group)
    assert type(answer) is tuple
    for row in answer:
        assert type(row) is tuple and len(row) == 3
        assert all(type(value) is int for value in row) and row[1] > 0
    assert answer == expected, (tables, edges, group, answer, expected)


def examples():
    verify(((),), (), 1)
    root = ((2, 1, MIN, 7), (2, 1, MIN, 7), (-4, 2, MIN, 9), (0, 1, MAX, 0))
    verify((root,), (), 2)
    verify((root, ()), ((0, 1, 2),), 2)
    verify((root, ((3, 0, 7, 4),)), ((0, 1, 1),), 3)
    # Each child alone has a match but their shared parent key cannot agree.
    verify((root, ((4, 1, 0, 0),), ((5, 2, 0, 0),)),
           ((0, 1, 1), (0, 1, 1)), 3)

    # Alternate between two key values or keep the same value at each step.
    step = ((-2, 1, 2, -5), (3, 2, 1, 8), (3, 2, 1, 8), (0, 0, 0, 1))
    verify((step,) * 5, tuple((i, 2, 1) for i in range(4)), 3)
    # Two children agree on the group column while another has its own child.
    verify((step,) * 6, ((0, 1, 2), (0, 1, 1), (0, 2, 1),
                         (3, 2, 1), (3, 1, 2)), 1)

    # Force both compact and sparse probing, including holes and either bound.
    sparse = ((7, 1, 1, MIN), (-8, 1, 1, MAX))
    for base in (-4, MIN, MAX - 2):
        dense = ((1, base, 0, 0), (-3, base + 2, 0, 0), (3, base + 2, 0, 0))
        keys = (max(MIN, base - 1), base, base + 1, base + 2,
                min(MAX, base + 3), MIN, MAX)
        rows = tuple((w, k, s, k) for w, k in enumerate(keys) for s in (MIN, MAX, 0))
        verify((rows, dense, sparse), ((0, 1, 1), (0, 2, 3)), 3)
        verify((rows, dense), ((0, 1, 1),), 2)


def seeded(seed):
    rng = Random(seed)
    size = rng.randint(1, 6)
    keys = (0, 0, -1, 1) if seed % 3 else (MIN, MAX, 0, 0)
    weights = (0, 1, -1, 2, -5, MIN, MAX)
    tables = []
    for _ in range(size):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append((rng.choice(weights), *(rng.choice(keys) for _ in range(3))))
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(size)] = ()
    edges = tuple((rng.randrange(i), rng.randint(1, 3), rng.randint(1, 3))
                  for i in range(1, size))
    verify(tuple(tables), edges, rng.randint(1, 3))


def fanout():
    # Every choice is valid. The sum of products factors into twelve sums.
    root = ((MIN, -77, 0, 42),) * 64
    child = ((MAX, -77, 0, 42),) * 64
    edges = ((0, 1, 1),) * 11
    count = 64 ** 12
    verify((root,) + (child,) * 11, edges, 3,
           ((42, count, (64 * MIN) * (64 * MAX) ** 11),))
    cancelling = ((1, -77, 0, 42), (-1, -77, 0, 42)) * 32
    verify((root,) + (child,) * 10 + (cancelling,), edges, 3, ((42, count, 0),))


if __name__ == "__main__":
    examples()
    for seed in range(256):
        seeded(seed)
    fanout()
    print("Passed fixed cases, 256 seeded exhaustive comparisons and both fanout checks.")
