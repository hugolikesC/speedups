"""Compare the specialist with bounded enumeration on the replay schema."""

import importlib.util
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 3), (1, 2, 1), (1, 2, 3), (0, 1, 1))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 32768
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            n, total = totals.get(label, (0, 0))
            totals[label] = n + 1, total + prod(row[0] for row in rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def check(tables, edges=EDGES, group=3):
    assert edges == EDGES and group == 3
    expected = oracle(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple and actual == expected, (tables, expected, actual)
    for row in actual:
        assert type(row) is tuple and all(type(x) is int for x in row)
    backwards = tuple(tuple(reversed(table)) for table in tables)
    assert solve(backwards, edges, group) == expected
    return actual


def hand_checks():
    tables = (
        ((-2, 17, 5, -5), (1, 17, 5, -5), (0, 17, 5, 60), (-2, 18, 5, -5)),
        ((3, 0, 42, 17), (3, 0, 42, 17), (-1, 0, 42, 18), (1, 0, 44, 17)),
        ((2, 42, 0, 8), (-3, 42, 1, 8), (1, 44, 2, 8)),
        ((2, 1, 0, 42), (1, 2, 0, 42)),
        ((0, 17, 0, 0), (2, 17, 0, 0), (-1, 18, 0, 0)),
    )
    assert check(tables) == ((-5, 36, 42), (60, 16, 0))
    cancelling = tables[:2] + (((2, 42, 0, 8), (-2, 42, 0, 8)),) + tables[3:]
    assert check(cancelling) == ((-5, 36, 0), (60, 16, 0))
    assert check(tables[:3] + (((1, 0, 0, 99),),) + tables[4:]) == ()
    for i in range(5):
        assert check(tables[:i] + ((),) + tables[i+1:]) == ()
    large = (((LOW, HIGH, HIGH, HIGH),) * 3,) * 5
    assert check(large) == ((HIGH, 3**5, (3 * LOW)**5),)


def random_case(seed):
    rng = Random(seed)
    keys = ((0,), (-7, 12), (LOW, -10009, 0, 1037, HIGH), tuple(range(-5, 6)))[seed % 4]
    weights = (LOW, -111, -2, 0, 1, 8, HIGH)
    session, phase = rng.choice(keys), rng.choice(keys)
    tables = []
    for table in range(5):
        rows = []
        for i in range(rng.randrange(1, 5)):
            if i and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            if i == 0 and seed % 3:
                if table in (0, 4):
                    row[1] = session
                elif table == 1:
                    row[2], row[3] = phase, session
                elif table == 2:
                    row[1] = phase
                else:
                    row[3] = phase
            rows.append(tuple(row))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 13 == 0:
        tables[(seed // 13) % 5] = ()
    return tuple(tables)


def main(path):
    spec = importlib.util.spec_from_file_location("replay_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (0, 1, 2, 19):
        for n in (1, 3, 7, 11, 16):
            check(*app.generate(seed, n))
    hand_checks()
    for seed in range(256):
        check(random_case(seed))
    print("Passed application, hand and 256 randomized checks including reversed tables")


if __name__ == "__main__":
    main(sys.argv[1])
