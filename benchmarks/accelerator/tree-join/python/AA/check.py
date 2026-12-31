"""Compare against enumerating all row choices on small trees."""

import sys
from itertools import permutations, product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def exhaustive(tables, edges, group):
    matches = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            matches.setdefault(label, []).append(prod(row[0] for row in rows))
    return tuple((k, len(xs), sum(xs)) for k, xs in sorted(matches.items()))


def check(tables, edges, group, expected=None):
    answer = solve(tables, edges, group)
    assert type(answer) is tuple
    for item in answer:
        assert type(item) is tuple and len(item) == 3
        assert all(type(x) is int for x in item)
    if expected is None:
        expected = exhaustive(tables, edges, group)
    assert answer == expected, (tables, edges, group, answer, expected)


def examples():
    root = ((3, HIGH, 0, 0), (0, LOW, 1, 1), (-3, HIGH, 0, 0), (2, 0, 1, 0))
    check((root + root[-1:],), (), 1, ((LOW, 1, 0), (0, 2, 4), (HIGH, 2, 0)))
    check(((),), (), 3, ())
    check((root, ()), ((0, 1, 2),), 1, ())
    check((root, ((1, 7, 0, 0),)), ((0, 1, 1),), 3, ())

    # Join values alternate along this chain, revisiting the starting key.
    start = ((2, 11, 1, 0), (-3, -7, 2, 0))
    flip = ((1, 1, 2, 0), (-2, 2, 1, 0))
    check((start, flip, flip, flip), ((0, 2, 1), (1, 2, 1), (2, 2, 1)),
          1, ((-7, 1, -12), (11, 1, -4)))

    # A star can have both a cancellation and a zero root weight.
    star = (
        ((2, -4, 1, 2), (-1, -4, 1, 2), (0, 9, 2, 2), (3, 8, 1, 3), (1, 13, 2, 2)),
        ((2, 1, 0, 0), (-2, 1, 0, 0), (3, 2, 0, 0)),
        ((5, 0, 1, 0), (7, 0, 1, 0), (11, 0, 2, 0)),
        ((-1, 0, 0, 2),) * 2,
        ((3, 0, -4, 0), (2, 0, 9, 0), (4, 0, 13, 0)),
    )
    edges = ((0, 2, 1), (0, 2, 2), (0, 3, 3), (0, 1, 2))
    check(star, edges, 1, ((-4, 16, 0), (9, 2, 0), (13, 2, -264)))
    for order in permutations(range(4)):
        reordered = (star[0],) + tuple(star[i + 1] for i in order)
        links = tuple(edges[i] for i in order)
        for group in (1, 2, 3):
            check(reordered, links, group)

    # Table one shares its outgoing key with both a child and a sibling.
    tree = (
        ((3, 9, 1, 4), (-1, 5, 2, 1), (3, 3, 3, 2)),
        ((2, 1, 10, 12), (-1, 1, 10, 12), (1, 2, 11, 13), (1, 3, 11, 13)),
        ((5, 0, 0, 1), (2, 0, 0, 2)),
        ((-2, 1, 0, 0), (1, 3, 0, 0)),
        ((4, 0, 0, 10), (1, 0, 0, 11)),
        ((2, 0, 12, 0), (3, 0, 13, 0)),
    )
    edges = ((0, 2, 1), (0, 2, 3), (1, 1, 1), (1, 2, 3), (1, 3, 2))
    check(tree, edges, 1, ((9, 2, -240),))
    check(tree[:3] + (tree[3][1:],) + tree[4:], edges, 1, ())
    # Swap the root's children so the leaf absorbs the prior sibling factor.
    reordered = (tree[0], tree[2], tree[1]) + tree[3:]
    links = ((0, 2, 3), (0, 2, 1), (2, 1, 1), (2, 2, 3), (2, 3, 2))
    check(reordered, links, 1, ((9, 2, -240),))


def seeded():
    for seed in range(256):
        rng = Random(seed)
        n = rng.randrange(1, 7)
        domain = (LOW, 0, HIGH) if seed % 5 == 0 else (-1, 0, 1)
        weights = (LOW, -2, -1, 0, 1, 2, HIGH)
        tables = []
        edges = []
        for c in range(n):
            if c:
                parent = (0, c - 1, rng.randrange(c))[seed % 3]
                a, b = rng.randrange(1, 4), rng.randrange(1, 4)
                edges.append((parent, a, b))
            rows = []
            for i in range(rng.randrange(1, 4)):
                if i and rng.randrange(4) == 0:
                    rows.append(rows[0])
                    continue
                row = [rng.choice(weights)] + [rng.choice(domain) for _ in range(3)]
                if c and i == 0 and seed % 2:
                    row[b] = tables[parent][0][a]
                rows.append(tuple(row))
            tables.append(tuple(rows))
        for group in (1, 2, 3):
            check(tuple(tables), tuple(edges), group)


def fanout():
    # Closed forms only. Enumerating 65**12 choices is infeasible.
    first = ((HIGH, -1, -1, -1),) * 65
    other = ((LOW, -1, -1, -1),) * 65
    tables = (first,) + (other,) * 11
    count = 65**12
    total = count * HIGH * LOW**11
    assert count > 2**64 and total < -(2**64)
    for parents in ((0,) * 11, tuple(range(11)), tuple(i // 2 for i in range(11))):
        edges = tuple((p, 1 + i % 3, 1 + (i + 1) % 3) for i, p in enumerate(parents))
        check(tables, edges, 3, ((-1, count, total),))
        cancel = ((1, -1, -1, -1), (-1, -1, -1, -1))
        check(tables[:-1] + (cancel,), edges, 3, ((-1, 2 * 65**11, 0),))


if __name__ == "__main__":
    examples()
    seeded()
    fanout()
    print("Examples, 768 seeded comparisons and large fanout checks passed.")
