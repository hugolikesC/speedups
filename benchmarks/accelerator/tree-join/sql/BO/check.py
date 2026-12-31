"""Compare the generated statement with direct enumeration of row choices."""

import sqlite3
import sys
from contextlib import closing
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import query

MIN = -(1 << 31)
MAX = (1 << 31) - 1


def exhaustive(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[i][b] for i, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def execute(tables, edges, group):
    sql = query(edges, group)
    assert type(sql) is str and sql == query(edges, group)
    assert ";" not in sql and sql.startswith(("WITH ", "SELECT "))
    with closing(sqlite3.connect(":memory:")) as db:
        for i, table in enumerate(tables):
            db.execute(f"CREATE TABLE t{i}(w INTEGER, k1 INTEGER, k2 INTEGER, k3 INTEGER)")
            db.executemany(f"INSERT INTO t{i} VALUES (?, ?, ?, ?)", table)
        cursor = db.execute(sql)
        assert tuple(c[0] for c in cursor.description) == ("label", "count", "weighted_total")
        result = tuple(cursor)
    assert all(type(x) is int for row in result for x in row)
    return result


def compare(tables, edges, group, expected=None):
    answer = exhaustive(tables, edges, group)
    if expected is not None:
        assert answer == expected, (answer, expected)
    actual = execute(tables, edges, group)
    assert actual == answer, (tables, edges, group, actual, answer)


def examples():
    compare(((),), (), 1, ())
    single = ((MIN, 1, 4, MAX), (MAX, 2, 4, MAX), (0, -1, 3, MIN),
              (6, 3, 2, -1), (6, 3, 2, -1))
    compare((single,), (), 3, ((MIN, 1, 0), (-1, 2, 12), (MAX, 2, -1)))
    extremes = ((MIN, MIN, 0, 0), (MAX, MAX, 0, 0))
    compare((extremes, extremes), ((0, 1, 1),), 1,
            ((MIN, 1, 1 << 62), (MAX, 1, MAX * MAX)))

    # A repeated root, cancelling child weights, and a missing grandchild key.
    tables = (
        ((2, -5, 11, 11), (2, -5, 11, 11), (-4, 7, 12, 12), (1, 9, 11, 11)),
        ((3, -5, 2, 11), (-3, -5, 2, 11), (7, 7, 1, 12), (1, 9, 17, 11)),
        ((5, 11, 13, 7), (2, 11, 13, 7), (1, 12, 13, 7)),
        ((2, 2, 7, 7), (4, 2, 7, 7), (3, 1, 7, 7)),
        ((1, 0, 0, 11), (1, 0, 0, 12)),
    )
    edges = ((0, 1, 1), (0, 2, 1), (1, 2, 1), (0, 2, 3))
    compare(tables, edges, 1, ((-5, 16, 0), (7, 1, -84)))
    compare(tables, edges, 2, ((11, 16, 0), (12, 1, -84)))
    compare(tables, edges, 3)
    compare(tables[:3] + ((),) + tables[4:], edges, 1, ())
    compare(tables[:4] + (((1, 0, 0, 99),),), edges, 2, ())

    rotating = ((2, -1, 0, 1), (-3, 0, 1, -1), (1, 1, -1, 0))
    two = (rotating + (rotating[0],), rotating + ((0, -1, -1, 1),))
    for a, b, group in product((1, 2, 3), repeat=3):
        compare(two, ((0, a, b),), group)
    compare((rotating,) * 6, tuple((p, 2, 1) for p in range(5)), 1)
    pair = ((2, 4, 4, 4), (-3, -4, -4, -4))
    compare((pair,) * 12, tuple((p, 1, 1) for p in range(11)), 1)
    compare((pair,) * 12, tuple((p, 2, 1) for p in range(11)), 1)
    compare((pair,) * 12, ((0, 1, 1),) * 11, 1)

    # A hand calculation for eight choices in each of six tables.
    repeated = tuple(((-127 if i == 0 else 127, -2, -2, -2),) * 8 for i in range(6))
    layout = ((0, 1, 1), (0, 2, 1), (1, 1, 2), (1, 2, 2), (3, 3, 1))
    assert execute(repeated, layout, 1) == ((-2, 8 ** 6, -(8 * 127) ** 6),)


def tiny(seed):
    rng = Random(seed)
    keys = (MIN, -2, -1, 0, 0, 1, 2, MAX)
    edges = []
    tables = []
    for i in range(rng.randrange(1, 8)):
        if i:
            parent = rng.randrange(i)
            a, b = rng.randrange(1, 4), rng.randrange(1, 4)
            edges.append((parent, a, b))
        table = []
        for j in range(rng.randrange(1, 4)):
            if j and rng.randrange(4) == 0:
                table.append(table[0])
                continue
            row = [rng.randrange(-4, 5), *(rng.choice(keys) for _ in range(3))]
            if i and j == 0 and seed % 3:
                row[b] = tables[parent][0][a]
            table.append(tuple(row))
        tables.append(tuple(table))
    if seed % 17 == 0:
        tables[rng.randrange(len(tables))] = ()
    return tuple(tables), tuple(edges), rng.randrange(1, 4)


if __name__ == "__main__":
    examples()
    for seed in range(192):
        compare(*tiny(seed))
    print("SQLite examples and 192 seeded exhaustive comparisons passed.")
