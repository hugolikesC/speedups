"""Compare with direct enumeration on small joins and exact hand calculations."""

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
    contributions = {}
    for choice in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if choice[parent][a] != choice[child][b]:
                break
        else:
            label = choice[0][group]
            contributions.setdefault(label, []).append(prod(row[0] for row in choice))
    return tuple(
        (key, len(items), sum(items)) for key, items in sorted(contributions.items())
    )


def check(tables, edges, group, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group)
    answer = solve(tables, edges, group)
    assert type(answer) is tuple
    assert all(type(row) is tuple and len(row) == 3 for row in answer)
    assert all(type(value) is int for row in answer for value in row)
    assert answer == expected, (answer, expected, edges, group)


def examples():
    check(((),), (), 1, ())
    rows = ((4, HIGH, 0, 1), (7, LOW, 1, 2), (0, 0, 2, 2), (-7, LOW, 1, 2))
    check((rows,), (), 1, ((LOW, 2, 0), (0, 1, 0), (HIGH, 1, 4)))
    check((rows, ()), ((0, 1, 1),), 3, ())

    # Equalities cycle through the same three key values down a chain.
    ring = ((2, 1, 2, 0), (-3, 2, 3, 0), (5, 3, 1, 0))
    edges = ((0, 2, 1), (1, 2, 1), (2, 2, 1))
    check((ring,) * 4, edges, 1, ((1, 1, -60), (2, 1, 90), (3, 1, -150)))

    # Both children match some parent, but no parent matches both.
    check((ring, ring[:1], ring[1:]), ((0, 1, 1), (0, 1, 1)), 2, ())
    check((ring, rows), ((0, 1, 1),), 1, ())

    # Three distinct parent columns, two children on the same column and
    # two grandchildren. A repeated key also returns in nonadjacent runs.
    blocks = ((1, 10, 20), (-1, 10, 21), (1, 11, 20), (7, 42, 20), (1, 10, 20))
    root = tuple((i % 7 - 3, *keys) for keys in blocks for i in range(32))
    child = ((2, 10, 8, 7), (2, 10, 8, 7), (-1, 11, 9, 5))
    leaves = (
        child,
        ((3, 20, 4, 1), (0, 21, 5, 2)),
        ((-1, 1, 1, 1), (4, -1, 2, 2)),
        ((7, 0, 10, 0), (1, 0, 11, 0)),
        ((5, 8, 8, 8), (9, 9, 9, 9)),
        ((2, 0, 0, 7), (1, 0, 0, 5)),
    )
    edges = ((0, 2, 1), (0, 3, 1), (0, 1, 1), (0, 2, 2), (1, 2, 1), (1, 3, 3))
    tables = (root, *leaves)
    expected = exhaustive(tables, edges, 1)
    check(tables, edges, 1, expected)
    shuffled = list(root)
    Random(1).shuffle(shuffled)
    check((tuple(shuffled), *leaves), edges, 1, expected)
    check(tables, edges, 1, expected)


def run_changes():
    # Isolated disruptions away from the first, middle and last samples.
    # Unused columns vary even when the projection is constant.
    rows = tuple(
        (i - 50, HIGH if i in (17, 19, 73) else LOW, i, -i)
        for i in range(112)
    )
    check((rows,), (), 1)
    aligned = ((-3, HIGH, 0, 0), (3, HIGH, 0, 0), (2, LOW, 0, 0))
    check((rows, aligned), ((0, 1, 1),), 1)

    # Vary only the child key inside long runs, including failed lookups.
    child = ((4, 1, 0, 0), (1, 0, 0, 0), (-1, 0, 0, 0))
    for seed in range(24):
        rng = Random(seed)
        root = []
        for label in (2, 1, 2, 3):
            fixed = rng.randrange(2)
            for i in range(32):
                key = rng.randrange(3) if seed % 2 or i in (10, 22) else fixed
                root.append((rng.randrange(-8, 9), label, key, i))
        check((tuple(root), child), ((0, 2, 1),), 1)


def differential():
    for seed in range(240):
        rng = Random(seed)
        tables = []
        edges = []
        keys = (LOW, -1, 0, 1, HIGH) if seed % 3 else (0, 1)
        for i in range(rng.randrange(1, 7)):
            if i:
                parent = rng.randrange(i)
                a, b = rng.randrange(1, 4), rng.randrange(1, 4)
                edges.append((parent, a, b))
            rows = []
            for j in range(rng.randrange(0 if seed % 5 == 0 else 1, 4)):
                if j and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                    continue
                weight = rng.choice((LOW, HIGH, -5, -1, 0, 0, 1, 3))
                row = [weight] + [rng.choice(keys) for _ in range(3)]
                if i and not j and seed % 2 and tables[parent]:
                    # Preserve one matching assignment in many of the trees.
                    row[b] = tables[parent][0][a]
                rows.append(tuple(row))
            tables.append(tuple(rows))
        check(tuple(tables), tuple(edges), rng.randrange(1, 4))


def large_fanout():
    # Every choice matches. Compute both answers without enumerating choices.
    table = ((LOW, HIGH, HIGH, HIGH),) * 1024
    edges = tuple(((i - 1) // 2, 1 + i % 3, 1 + (i + 1) % 3) for i in range(1, 12))
    check((table,) * 12, edges, 2, ((HIGH, 1 << 120, 1 << 492),))
    cancel = ((1, HIGH, HIGH, HIGH), (-1, HIGH, HIGH, HIGH)) * 512
    check((table,) * 11 + (cancel,), edges, 2, ((HIGH, 1 << 120, 0),))


if __name__ == "__main__":
    examples()
    run_changes()
    differential()
    large_fanout()
    print("Examples, run changes, 240 seeded trees and both large fanout checks passed")
