"""Tiny differential checks for the fan assembly specialist."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 2, 1), (0, 2, 2), (0, 3, 1), (1, 2, 1), (2, 3, 1))
LOW = -(2**31)
HIGH = 2**31 - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 10_000
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def compare(tables, edges=EDGES, group=1):
    assert len(tables) == 6 and edges == EDGES and group == 1
    expected = oracle(tables, edges, group)
    answer = solve(tables, edges, group)
    assert type(answer) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in answer)
    assert answer == expected, (tables, answer, expected)
    reversed_rows = tuple(table[::-1] for table in tables)
    assert solve(reversed_rows, edges, group) == expected
    return answer


def hand_checks():
    # A negative finish is a legitimate key. Missing rims and models cannot match.
    tables = (
        ((0, HIGH, -7, -1), (-1, LOW, -7, -1), (2, 2, 99, -1), (3, 3, -7, 0)),
        ((2, -7, 0, 4), (3, -7, 9, 8)),
        ((5, 81, -7, 99), (-5, 81, -7, 99)),
        ((2, -1, 4, 1),),
        ((2, 0, 1, 1),) * 2,
        ((-3, 99, 2, 1),),
    )
    assert compare(tables) == ((LOW, 4, 0), (HIGH, 4, 0))
    assert compare(tables[:-1] + (((-3, 98, 2, 1),),)) == ()
    lots = ((HIGH, LOW, LOW, LOW),) * 4
    assert compare((lots,) * 6) == ((LOW, 4**6, (4 * HIGH)**6),)
    for missing in range(6):
        assert compare(tuple(() if i == missing else lots for i in range(6))) == ()


def varied(seed):
    rng = Random(seed)
    keys = rng.choice(((LOW, HIGH, -8071, 66), (-1, 0, 1), (0,), (-1, 4, 999999)))
    weights = (LOW, -11, -1, 0, 1, 2, HIGH)
    tables = []
    for i in range(6):
        rows = [
            (rng.choice(weights), *(rng.choice(keys) for _ in range(3)))
            for _ in range(rng.randint(1, 3))
        ]
        if i and seed % 3:
            # Plant one compatible choice without restricting the other rows.
            p, a, b = EDGES[i - 1]
            first = list(rows[0])
            first[b] = tables[p][0][a]
            rows[0] = tuple(first)
        if rng.randrange(4) == 0:
            rows.append(rows[0])
        tables.append(rows)
    if seed % 13 == 0:
        tables[rng.randrange(6)] = []
    for table in tables:
        rng.shuffle(table)
    return tuple(map(tuple, tables))


def check(path):
    spec = spec_from_file_location("by_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (1, 2, 7, 49, 123):
        for n in (1, 2, 3, 4, 5, 8):
            compare(*app.generate(seed, n))
    hand_checks()
    for seed in range(300):
        compare(varied(seed))


if __name__ == "__main__":
    check(sys.argv[1])
    print("30 application cases, hand checks and 300 perturbed cases passed")
