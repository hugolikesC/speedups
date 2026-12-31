"""Independent checks for tree joins with signed weights."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def enumerate_groups(tables, edges, group):
    found = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = choice[0][group]
            found.setdefault(label, []).append(prod(row[0] for row in choice))
    return tuple(sorted((k, len(v), sum(v)) for k, v in found.items()))


def verify(tables, edges, group, expected):
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for item in result:
        assert type(item) is tuple and len(item) == 3
        assert all(type(x) is int for x in item)
    assert result == expected, (result, expected)


def examples():
    one = ((HIGH, 1, LOW, 8), (LOW, 1, LOW, 2), (0, 2, HIGH, -4),
           (5, 2, 0, 0), (5, 2, 0, 0))
    verify((one,), (), 2, ((LOW, 2, -1), (0, 2, 10), (HIGH, 1, 0)))
    verify(((),), (), 1, ())
    verify((one, ()), ((0, 1, 3),), 1, ())
    verify((one, ((4, 0, 0, 3),)), ((0, 1, 3),), 3, ())

    # Both siblings depend on the same parent column at two separate levels.
    # The first surviving group cancels. The last root key has no grandchild.
    tables = (
        ((3, 7, 0, -1), (3, 7, 0, -1), (-2, 8, 0, 5), (0, 8, 0, 6),
         (42, 9, 0, 7), (42, 9, 0, 7)),
        ((2, 0, 7, 4), (-1, 0, 7, 4), (3, 0, 8, 8), (5, 0, 9, 999)),
        ((4, 7, 0, 0), (4, 7, 0, 0), (-1, 8, 0, 0), (1, 9, 0, 0)),
        ((1, 4, 0, 0), (-1, 4, 0, 0), (-2, 8, 0, 0)),
        ((3, 0, 4, 0), (1, 0, 8, 0)),
    )
    edges = ((0, 1, 2), (0, 1, 1), (1, 3, 1), (1, 3, 2))
    verify(tables, edges, 3, ((-1, 16, 0), (5, 1, -12), (6, 1, 0)))
    verify(tables, edges, 1, ((7, 16, 0), (8, 2, -12)))

    # The two paths alternate keys 1 and 2. Recurring keys at different
    # depths must never share the same cached answer.
    alternating = (
        ((2, 1, -1, 9), (3, 2, 1, 4)),
        ((-3, 1, 2, 0), (5, 2, 1, 0)),
        ((7, 2, 1, 0), (11, 1, 2, 0)),
        ((13, 1, 2, 0), (17, 2, 1, 0)),
    )
    path = ((0, 1, 1), (1, 2, 1), (2, 2, 1))
    verify(alternating, path, 1, ((1, 1, -546), (2, 1, 2805)))


def tiny(seed):
    rng = Random(seed)
    n = rng.randrange(1, 7)
    edges = tuple((rng.randrange(i), rng.randrange(1, 4), rng.randrange(1, 4))
                  for i in range(1, n))
    planted = seed % 3 != 0
    keys = ((0,), (-1, 0, 1), (LOW, 0, HIGH), (-7, 1, 2, 5))[seed % 4]
    tables = []
    for i in range(n):
        rows = []
        for j in range(rng.randrange(1 if planted else 0, 5)):
            if j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.choice((LOW, -3, -1, 0, 1, 4, HIGH))]
            row.extend(rng.choice(keys) for _ in range(3))
            if planted and i and j == 0:
                parent, a, b = edges[i - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    return tuple(tables), edges


def huge_fanout():
    # Every key is identical. Each of the twelve tables contributes 2**8
    # independent choices and each nonroot weight contributes -2**31.
    root = ((HIGH, LOW, LOW, LOW),) * 256
    child = ((LOW, LOW, LOW, LOW),) * 256
    tables = (root,) + (child,) * 11
    expected = ((LOW, 1 << 96, -(HIGH << (96 + 31 * 11))),)
    verify(tables, ((0, 1, 1),) * 11, 3, expected)
    chain = tuple((i, i % 3 + 1, (i + 1) % 3 + 1) for i in range(11))
    verify(tables, chain, 2, expected)


def main():
    examples()
    for seed in range(240):
        tables, edges = tiny(seed)
        for group in (1, 2, 3):
            verify(tables, edges, group, enumerate_groups(tables, edges, group))
    huge_fanout()
    print("Hand cases, 720 exhaustive comparisons and both large fanouts passed")


if __name__ == "__main__":
    main()
