"""Compare the SQLite control with enumeration on small integer inputs."""

import sqlite3
import sys
from contextlib import closing
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import query


def exhaustive(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if any(rows[p][a] != rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = rows[0][group]
        count, total = totals.get(label, (0, 0))
        totals[label] = (count + 1, total + prod(row[0] for row in rows))
    return tuple((label, *totals[label]) for label in sorted(totals))


def check(tables, edges, group, expected=None):
    # Bound all partial products, counts and absolute sums before running SQL.
    bound = prod(max(1, len(t), sum(abs(row[0]) for row in t)) for t in tables)
    assert bound < 2**63
    reference = exhaustive(tables, edges, group)
    if expected is not None:
        assert reference == expected
    sql = query(edges, group)
    assert type(sql) is str and sql == query(edges, group)
    with closing(sqlite3.connect(":memory:")) as db:
        for i, table in enumerate(tables):
            db.execute(f"CREATE TABLE t{i} (w INTEGER, k1 INTEGER, k2 INTEGER, k3 INTEGER)")
            db.executemany(f"INSERT INTO t{i} VALUES (?, ?, ?, ?)", table)
        cursor = db.execute(sql)
        assert tuple(col[0] for col in cursor.description) == ("label", "count", "weighted_total")
        actual = tuple(cursor)
    assert all(type(x) is int for row in actual for x in row)
    assert actual == reference, (tables, edges, group, actual, reference)


def examples():
    check(((),), (), 1, ())
    root = ((2, 3, 0, -8), (2, 3, 0, -8), (-4, 3, 0, -8), (0, 6, -1, 0), (4, 7, 2, 9))
    check((root,), (), 3, ((-8, 3, 0), (0, 1, 0), (9, 1, 4)))
    check((root, ()), ((0, 2, 3),), 1, ())
    check((root, ((1, 99, 99, 99),)), ((0, 3, 1),), 2, ())

    # Two siblings share the same root key. One also constrains a grandchild.
    branch = (
        ((2, 7, -2, 9), (-1, 7, 8, 7), (0, -4, -2, 7), (3, 11, 4, -5)),
        ((3, 0, -2, 5), (-3, 8, -2, 5), (2, 0, 8, 6)),
        ((4, -2, -1, 0), (2, 8, 1, 1)),
        ((5, 2, 7, 5), (6, 5, 5, 5), (-1, 7, 6, 6)),
    )
    check(branch, ((0, 2, 2), (0, 2, 1), (1, 3, 3)), 1, ((-4, 4, 0), (7, 5, 4)))

    # Alternating keys revisit the same two values, with duplicate choices at 1.
    link = ((2, 0, 1, 4), (-1, 1, 0, 4), (-1, 1, 0, 4))
    chain = tuple((i, 2, 1) for i in range(4))
    check((link,) * 5, chain, 1, ((0, 4, 32), (1, 8, -32)))

    low, high = -(2**31), 2**31 - 1
    extremes = (((high, high, high, 0), (low, low, high, -5)), ((high, 1, -1, high),))
    check(extremes, ((0, 2, 3),), 1, ((low, 1, low * high), (high, 1, high * high)))

    # Equal keys recur through all twelve tables, so every choice matches.
    pair = ((4, -7, -7, -7), (-1, -7, -7, -7))
    edges = tuple(((c - 1) // 2, 1 + c % 3, 1 + (c + 1) % 3) for c in range(1, 12))
    check((pair,) * 12, edges, 2, ((-7, 2**12, 3**12),))


def seeded_case(seed):
    rng = Random(seed)
    keys = (-(2**31), -1, 0, 1, 2**31 - 1)
    size = rng.randrange(1, 6)
    edges = tuple(
        (rng.randrange(c), rng.randint(1, 3), rng.randint(1, 3))
        for c in range(1, size)
    )
    tables = []
    for i in range(size):
        rows = [
            (rng.randint(-4, 4), *(rng.choice(keys) for _ in range(3)))
            for _ in range(rng.randint(1, 4))
        ]
        if i and seed % 2 == 0:
            # Plant one whole matching selection in half the cases.
            parent, a, b = edges[i - 1]
            first = list(rows[0])
            first[b] = tables[parent][0][a]
            rows[0] = tuple(first)
        if rng.randrange(3) == 0:
            rows.append(rows[0])
        tables.append(tuple(rows))
    if seed % 11 == 0:
        tables[rng.randrange(size)] = ()
    return tuple(tables), edges, rng.randint(1, 3)


if __name__ == "__main__":
    examples()
    for seed in range(200):
        check(*seeded_case(seed))
    print("Eight fixed and 200 seeded SQLite comparisons passed")
