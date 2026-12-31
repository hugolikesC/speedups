"""Compare the specialist against exhaustive choices on tiny CJ inputs."""

import os
import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


EDGES = ((0, 1, 2), (1, 1, 3), (2, 1, 2), (0, 2, 3))
LOW, HIGH = -(2**31), 2**31 - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 60_000
    answer = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = answer.get(label, (0, 0))
            answer[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *answer[label]) for label in sorted(answer))


def compare(tables, edges=EDGES, group=3):
    assert edges == EDGES and group == 3
    expected = oracle(tables, edges, group)
    got = solve(tables, edges, group)
    assert type(got) is tuple
    assert all(type(row) is tuple and len(row) == 3 and
               all(type(v) is int for v in row) for row in got)
    assert got == expected, (tables, expected, got)
    return got


def examples():
    # An unchanged period can have a different label and vice versa.
    obs = ((1, 10, 7, HIGH), (3, 10, 7, LOW), (4, 10, 7, LOW),
           (-1, 10, 6, LOW), (8, 11, 6, -2), (2, 10, 5, 3),
           (0, 10, 7, 0), (-1, 10, 7, HIGH))
    routes = ((-1, 9, 10, 0), (-1, 9, 10, 0), (5, 8, 11, 0))
    turns = ((2, -2, HIGH, 9), (1, -3, 0, 8))
    markers = ((1, 0, -2, LOW),)
    reports = ((1, 0, 2, 7), (-1, 1, 3, 7), (2, 1, 1, 6))
    tables = obs, routes, turns, markers, reports
    got = compare(tables)
    assert got == ((LOW, 10, 8), (0, 4, 0), (HIGH, 8, 0))
    assert compare(tuple(rows[::-1] for rows in tables)) == got
    for i in range(5):
        assert compare(tables[:i] + ((),) + tables[i + 1:]) == ()
    extreme = (((LOW, LOW, LOW, LOW),) * 2,) * 5
    assert compare(extreme) == ((LOW, 32, 32 * LOW**5),)


def random_case(seed):
    rng = Random(seed)
    keys = rng.choice(((0,), (-1, 1), (LOW, 0, HIGH), (-83, -7, 23, 999),
                       tuple(range(-8, 9))))
    weights = (LOW, -3, -1, 0, 0, 1, 2, HIGH)
    empty = rng.randrange(5) if seed % 9 == 0 else -1
    tables = []
    for i in range(5):
        rows = []
        size = 0 if i == empty else rng.randint(1, 4)
        for _ in range(size):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            if i and not rows and empty == -1 and seed % 2 == 0:
                parent, a, b = EDGES[i - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(rows)
    for rows in tables:
        rng.shuffle(rows)
    return tuple(map(tuple, tables))


def check(path):
    spec = spec_from_file_location("cj_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    examples()
    for seed in (1, 2, 17):
        for n in (1, 2, 4, 7, 9):
            compare(*workload.generate(seed, n))
    for seed in range(384):
        compare(random_case(seed))
    print("Passed hand checks, 15 CJ workloads and 384 random cases.")


if __name__ == "__main__":
    check(sys.argv[1])
