"""Compare AM's specialist with bounded enumeration of physical rows."""

import importlib.util
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve

EDGES = ((0, 1, 3), (1, 1, 2), (0, 3, 1), (3, 2, 2))
MIN = -(1 << 31)
MAX = (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 10_000
    result = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            n, s = result.get(label, (0, 0))
            result[label] = n + 1, s + prod(row[0] for row in rows)
    return tuple((key, *result[key]) for key in sorted(result))


def compare(tables, edges, group):
    assert len(tables) == 5 and edges == EDGES and group == 2
    expected = oracle(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple and actual == expected, (tables, actual, expected)
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
    return actual


def hand_cases():
    blocks = (
        (2, 4, 9, 6), (1, 4, -5, 6), (17, 4, 11, 7),
        (-1, 4, 9, 6), (0, 4, 0, 6), (10, 5, 9, 6),
    )
    mics = ((2, 3, 0, 4), (2, 3, 0, 4), (1, 99, 1, 5))
    profiles = ((4, 1, 3, 0), (-1, 2, 3, 1))
    speakers = ((3, 6, 10, 1),)
    settings = ((1, 0, 10, 0), (0, 1, 10, 1))
    data = (blocks, mics, profiles, speakers, settings)
    assert compare(data, EDGES, 2) == ((-5, 8, 36), (0, 8, 0), (9, 16, 36))
    cancelled = ((5, 1, 3, 0), (-5, 1, 3, 0))
    silent = (blocks, mics, cancelled, speakers, settings)
    assert compare(silent, EDGES, 2) == ((-5, 8, 0), (0, 8, 0), (9, 16, 0))
    for i in range(5):
        assert compare(data[:i] + ((),) + data[i + 1:], EDGES, 2) == ()

    # One shared key, 8192^5 choices and a product of five minimum weights.
    repeated = ((MIN, MIN, MIN, MIN),) * 8192
    assert solve((repeated,) * 5, EDGES, 2) == ((MIN, 1 << 65, -(1 << 220)),)


def random_cases():
    domains = ((0,), (-2, -1, 0, 1, 2), (MIN, -789101, 31, MAX), (0, 0, 0, -7, MAX))
    for seed in range(240):
        rng = Random(seed)
        keys = domains[seed % len(domains)]
        weights = (MIN, MAX, -9, -1, 0, 1, 4)
        tables = []
        for _ in range(5):
            rows = []
            for _ in range(rng.randint(1, 4)):
                rows.append([rng.choice(weights), *(rng.choice(keys) for _ in range(3))])
            tables.append(rows)
        if rng.randrange(2):
            # Preserve a complete path even in sparse domains.
            for child, (parent, a, b) in enumerate(EDGES, 1):
                tables[child][0][b] = tables[parent][0][a]
        if seed % 13 == 0:
            tables[rng.randrange(5)].clear()
        for rows in tables:
            if len(rows) > 1 and rng.randrange(3) == 0:
                rows[-1] = rows[0]
            rng.shuffle(rows)
        compare(tuple(tuple(map(tuple, rows)) for rows in tables), EDGES, 2)


def check(path):
    spec = importlib.util.spec_from_file_location("venue_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 7, 31):
        for n in (1, 3, 6):
            compare(*workload.generate(seed, n))
    hand_cases()
    random_cases()


if __name__ == "__main__":
    check(sys.argv[1])
