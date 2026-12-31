"""Compare one SQLite SELECT with a Cartesian-product oracle."""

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
    groups = {}
    for rows in product(*tables):
        if any(rows[p][a] != rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = rows[0][group]
        count, total = groups.get(label, (0, 0))
        groups[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def execute(tables, edges, group):
    sql = query(edges, group)
    assert type(sql) is str and ";" not in sql
    with closing(sqlite3.connect(":memory:")) as db:
        for i, rows in enumerate(tables):
            db.execute(f"CREATE TABLE t{i}(w INTEGER, k1 INTEGER, k2 INTEGER, k3 INTEGER)")
            db.executemany(f"INSERT INTO t{i} VALUES (?,?,?,?)", rows)
        cursor = db.execute(sql)
        assert tuple(field[0] for field in cursor.description) == (
            "label", "count", "weighted_total"
        )
        result = tuple(cursor)
    assert all(type(value) is int for row in result for value in row)
    return result


def compare(tables, edges, group, expected=None):
    reference = exhaustive(tables, edges, group)
    if expected is not None:
        assert reference == expected, (reference, expected)
    actual = execute(tables, edges, group)
    assert actual == reference, (tables, edges, group, actual, reference)


def examples():
    lo, hi = -(2**31), 2**31 - 1
    compare(((),), (), 1, ())
    one = ((-7, 1, hi, 2), (0, 1, -3, 2), (7, 2, hi, 3), (1, 2, lo, 4))
    compare((one,), (), 2, ((lo, 1, 1), (-3, 1, 0), (hi, 2, 0)))
    compare((one, ()), ((0, 3, 1),), 2, ())
    compare((one, ((1, 5, 5, 5),)), ((0, 3, 1),), 2, ())

    # Two children use the same key. The deeper path goes from 5 to 3 to 5.
    tables = (
        ((2, 7, 5, 3), (2, 7, 5, 3), (-3, -4, 5, 3), (0, 2, 5, 3), (1, 9, 9, 2)),
        ((2, 5, 3, 0), (-1, 5, 3, 0), (4, 9, 1, 0)),
        ((3, 1, 1, 5), (3, 1, 1, 5)),
        ((4, 3, 0, 5),),
        ((-1, 5, 5, 5),),
    )
    edges = ((0, 2, 1), (0, 2, 3), (1, 2, 1), (3, 3, 2))
    compare(tables, edges, 1, ((-4, 4, 72), (2, 4, 0), (7, 8, -96)))
    compare(tables[:-1] + ((),), edges, 1, ())

    # A child with cancelling weights still contributes two matches.
    root = ((-2, 0, 8, 4), (3, 0, 8, 7))
    child = ((2, 8, 9, 9), (-2, 8, 9, 9))
    compare((root, child), ((0, 2, 1),), 3, ((4, 2, 0), (7, 2, 0)))

    # The lowest and highest labels reach both signed 64-bit limits.
    root = (
        (lo, lo, lo, 0), (lo, lo, lo, 0), (lo, hi, hi, 0),
        (hi, hi, 0, 0), (hi, 0, hi, 0),
    )
    child = (
        (hi, 0, 0, lo), (1, 0, 0, lo), (lo, 0, 0, hi),
        (hi, 0, 0, 0), (2, 0, 0, 0),
    )
    bounds = ((lo, 4, -(2**63)), (0, 1, hi * lo), (hi, 3, 2**63 - 1))
    compare((root, child), ((0, 2, 3),), 1, bounds)

    chain = (((2, 1, 2, 3),) * 2,) * 12
    links = tuple((i, i % 3 + 1, i % 3 + 1) for i in range(11))
    compare(chain, links, 3, ((3, 2**12, 4**12),))

    # Eight equal choices per table. Check the product directly.
    star = (((-2, -7, -7, -7),) * 8,) + (((2, -7, -7, -7),) * 8,) * 11
    assert execute(star, ((0, 2, 3),) * 11, 2) == ((-7, 8**12, -(16**12)),)


def tiny(seed):
    rng = Random(seed)
    n = rng.randrange(1, 8)
    edges = tuple(
        (rng.randrange(c), rng.randrange(1, 4), rng.randrange(1, 4))
        for c in range(1, n)
    )
    tables = []
    for i in range(n):
        rows = []
        for _ in range(rng.randrange(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.randrange(-4, 5)] + [rng.randrange(-2, 3) for _ in range(3)]
            # Plant one matching assignment in alternate cases.
            if i and not rows and seed % 2 == 0:
                parent, a, b = edges[i - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    if seed % 13 == 1:
        tables[rng.randrange(n)] = ()
    return tuple(tables), edges, rng.randrange(1, 4)


if __name__ == "__main__":
    examples()
    for seed in range(192):
        compare(*tiny(seed))
    print("SQLite examples and 192 seeded exhaustive comparisons passed.")
