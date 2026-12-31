"""Compare generated SQL with complete enumeration of small Cartesian products."""

import os
import sqlite3
import sys
from contextlib import closing
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import query


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def exhaustive(tables, edges, group):
    answers = {}
    for rows in product(*tables):
        if all(rows[parent][a] == rows[i][b]
               for i, (parent, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            number, total = answers.get(label, (0, 0))
            answers[label] = number + 1, total + prod(row[0] for row in rows)
    return tuple((label, *answers[label]) for label in sorted(answers))


def compare(tables, edges, group, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group)
    sql = query(edges, group)
    assert type(sql) is str and query(edges, group) == sql
    assert sql.count(" AS MATERIALIZED (") == len(edges)
    with closing(sqlite3.connect(":memory:")) as db:
        schema = ", ".join(f"{name} INTEGER NOT NULL" for name in ("w", "k1", "k2", "k3"))
        for i, rows in enumerate(tables):
            db.execute(f"CREATE TABLE t{i} ({schema})")
            db.executemany(f"INSERT INTO t{i} VALUES (?, ?, ?, ?)", rows)
        cursor = db.execute(sql)
        assert tuple(col[0] for col in cursor.description) == ("label", "count", "weighted_total")
        actual = tuple(cursor)
    assert all(type(v) is int for row in actual for v in row)
    assert actual == expected, (sql, actual, expected)


def examples():
    root = ((2, HIGH, 3, 1), (-2, HIGH, 3, 1), (0, LOW, 4, 1),
            (-3, 0, 3, 2), (-3, 0, 3, 2))
    compare((root,), (), 1)
    compare(((),), (), 3)
    compare((root, ()), ((0, 2, 3),), 2)
    compare((root, ((1, 1, 2, 7),)), ((0, 2, 3),), 3)

    # Same parent column for two children. One child has a branch of its own.
    left = ((2, 3, LOW, 0), (2, 3, LOW, 0), (-1, 3, HIGH, -1), (1, 4, HIGH, 2))
    right = ((-2, 0, 0, 3), (5, 0, 0, 3), (1, 0, 0, 4))
    leaf = ((1, 1, LOW, 0), (-3, 0, HIGH, 1), (0, 1, LOW, 2))
    edges = ((0, 2, 1), (0, 2, 3), (1, 2, 2))
    for group in (1, 2, 3):
        compare((root, left, right, leaf), edges, group)
    compare((root, left, right, ()), edges, 1)

    # A signed product beyond the exact range of binary64, still within int64.
    compare((((LOW, LOW, 0, HIGH), (HIGH, HIGH, 0, LOW)),
             ((LOW, 0, LOW, 0), (HIGH, 0, HIGH, 0))), ((0, 1, 2),), 3)

    repeated = ((1, 7, 7, 7), (-1, 7, 7, 7))
    chain = tuple((i, 1 + i % 3, 1 + (i + 1) % 3) for i in range(11))
    compare((repeated,) * 12, chain, 2)

    # Eight choices per table, each of weight two. No expansion of the join.
    identical = ((2, -3, -3, -3),) * 8
    star = ((0, 1, 3),) * 11
    compare((identical,) * 12, star, 2, ((-3, 8 ** 12, 16 ** 12),))


def random_case(seed):
    rng = Random(seed)
    size = rng.randrange(1, 7)
    edges = tuple((rng.randrange(i), rng.randint(1, 3), rng.randint(1, 3))
                  for i in range(1, size))
    keys = rng.choice(((-1, 0, 1), (LOW, 0, HIGH), (0, 1), (-1,)))
    tables = []
    for i in range(size):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.randint(-3, 3)] + [rng.choice(keys) for _ in range(3)]
            # Half the seeds guarantee at least one complete assignment.
            if i and not rows and seed % 2 == 0:
                parent, a, b = edges[i - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    return tuple(tables), edges, rng.randint(1, 3)


if __name__ == "__main__":
    examples()
    for seed in range(192):
        compare(*random_case(seed))
    print("Deterministic examples and 192 seeded comparisons passed.")
