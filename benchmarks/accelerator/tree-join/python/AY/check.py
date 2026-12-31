"""Independent enumeration and large analytic checks for weighted tree joins."""

import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve

MIN = -(1 << 31)
MAX = (1 << 31) - 1


def exhaustive(tables, edges, group):
    answer = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b]
               for c, (p, a, b) in enumerate(edges, 1)):
            label = choice[0][group]
            n, total = answer.get(label, (0, 0))
            answer[label] = n + 1, total + prod(r[0] for r in choice)
    return tuple((label, *pair) for label, pair in sorted(answer.items()))


def compare(tables, edges, group, expected=None):
    reference = exhaustive(tables, edges, group)
    if expected is not None:
        assert reference == expected, (reference, expected)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
    assert actual == reference, (tables, edges, group, actual, reference)


def examples():
    compare(((),), (), 1, ())
    root = ((5, -7, 1, 9), (5, -7, 1, 9), (-10, -7, 1, 9),
            (0, 0, 2, 8), (MAX, MIN, 0, MAX))
    compare((root,), (), 1, ((MIN, 1, MAX), (-7, 3, 0), (0, 1, 0)))
    compare((root, ()), ((0, 1, 1),), 3, ())
    compare((root[:2],), (), 2, ((1, 2, 10),))
    compare((root[2:],), (), 3, ((8, 1, 0), (9, 1, -10), (MAX, 1, MAX)))

    # A zero-valued target survives two different foreign key references.
    root = ((2, 9, 4, 0), (3, 9, 4, 5), (-4, 8, -1, 0), (7, 7, 3, -1))
    child = ((0, 0, 0, 9), (-6, 1, 2, 8))
    compare((root, child), ((0, 1, 3),), 2, ((-1, 1, 24), (4, 2, 0)))

    # Keys trace 1 to 2 to 1 and 2 to 1 to 2 down a chain.
    chain = (((2, 1, 2, 0), (3, 2, 1, 0)),
             ((5, 2, 1, 0), (-2, 1, 2, 0)),
             ((1, 1, 2, 1), (0, 2, 1, 0)))
    compare(chain, ((0, 2, 1), (1, 2, 1)), 1, ((1, 1, 10), (2, 1, 0)))

    # Both siblings use one parent column. Only one cancels at key 1.
    tree = (((2, 1, 9, 5), (-1, 1, 9, 5), (10, 2, 3, 7)),
            ((4, 1, 8, 0), (-4, 1, 8, 0), (-2, 2, 4, 0)),
            ((3, 9, 1, 0), (3, 9, 2, 0), (5, 9, 2, 0)),
            ((1, 0, 0, 8), (1, 0, 0, 4)))
    edges = ((0, 1, 1), (0, 1, 2), (1, 2, 3))
    compare(tree, edges, 3, ((5, 4, 0), (7, 2, -160)))
    # A missing sibling rules out the row even after multiplying by zero.
    different = (((1, 0, 3, 7), (2, 0, 4, 8)),
                 ((7, 4, 0, 0),), ((0, 0, 2, -5),))
    compare(different, ((0, 2, 1), (0, 1, 1)), 3, ((8, 1, 0),))
    disjoint = (tree[0], tree[1][:2], tree[2][1:])
    compare(disjoint, edges[:2], 1, ())


def tiny(seed):
    rng = Random(seed)
    size = rng.randrange(1, 7)
    edges = tuple((rng.randrange(c), rng.randrange(1, 4), rng.randrange(1, 4))
                  for c in range(1, size))
    keys = (MIN, -1, 0, 1, MAX) if seed % 2 else (0, 1)
    weights = (MIN, -3, -1, 0, 1, 2, MAX)
    tables = []
    for c in range(size):
        rows = []
        for j in range(rng.randrange(1, 5)):
            if j and rng.randrange(4) == 0:
                rows.append(rows[0])
                continue
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            if c and j == 0 and seed % 3:
                p, a, b = edges[c - 1]
                row[b] = tables[p][0][a]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    compare(tuple(tables), edges, rng.randrange(1, 4))


def large_fanout():
    copies = 257
    root = ((MIN, MIN, 0, MAX),) * copies
    other = ((MAX, MIN, 0, MAX),) * copies
    tables = (root,) + (other,) * 11
    edges = tuple(((c - 1) // 2, c % 3 + 1, c % 3 + 1) for c in range(1, 12))
    count = copies ** 12
    assert count > 2 ** 64
    assert solve(tables, edges, 2) == ((0, count, count * MIN * MAX ** 11),)
    cancelling = ((-1, MIN, 0, MAX), (1, MIN, 0, MAX))
    assert solve((cancelling,) + tables[1:], edges, 2) == ((0, 2 * copies ** 11, 0),)


if __name__ == "__main__":
    examples()
    for seed in range(256):
        tiny(seed)
    large_fanout()
