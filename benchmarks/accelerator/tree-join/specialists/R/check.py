"""Differential tests for the print queue join on a supplied workload."""

import random
import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve

EDGES = ((0, 2, 2), (1, 1, 1), (1, 3, 1), (3, 2, 3))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 32768
    answers = {}
    for chosen in product(*tables):
        if any(chosen[p][a] != chosen[i][b] for i, (p, a, b) in enumerate(edges, 1)):
            continue
        key = chosen[0][group]
        n, w = answers.get(key, (0, 0))
        answers[key] = n + 1, w + prod(row[0] for row in chosen)
    return tuple((key, *answers[key]) for key in sorted(answers))


def verify(tables, edges=EDGES, group=1):
    expected = oracle(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert actual == expected, (tables, actual, expected)
    return actual


def edge_cases():
    # Five independent selections even when all the row objects coincide.
    extreme = ((LOW, HIGH, HIGH, HIGH),) * 2
    assert verify((extreme,) * 5) == ((HIGH, 32, 32 * LOW**5),)
    for i in range(5):
        tables = [extreme] * 5
        tables[i] = ()
        assert verify(tuple(tables)) == ()

    # Identical keys with one differing weight, in each of the three lower tables.
    for i in (2, 3, 4):
        rows = [((1, 9, 9, 9),)] * 5
        rows[i] = ((1, 9, 9, 9), (-2, 9, 9, 9), (1, 9, 9, 9))
        assert verify(tuple(rows)) == ((9, 3, 0),)
        rows[i] = ((0, 9, 9, 9),) * 3
        assert verify(tuple(rows)) == ((9, 3, 0),)

    # Each of two recipes has only one of the required branches.
    jobs = ((2, -12, 6, 0),)
    recipes = ((1, 4, 6, 0), (2, 3, 6, 1))
    workers = ((1, 4, 0, 0),)
    bins = ((2, 1, -7, 8),)
    trays = ((1, 1, 1, -7),)
    assert verify((jobs, recipes, workers, bins, trays)) == ()


def mutated(seed):
    rng = random.Random(seed)
    pool = rng.choice(((0,), (-1, 1), (LOW, -65001, 0, 73, HIGH), tuple(range(-8, 9))))
    weights = (LOW, -3, -1, 0, 1, 5, HIGH)
    tables = []
    for i in range(5):
        rows = []
        fixed = rng.choice(weights)
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            w = fixed if i >= 2 and seed % 3 == 0 else rng.choice(weights)
            rows.append((w, rng.choice(pool), rng.choice(pool), rng.choice(pool)))
        tables.append(rows)

    # Plant one working route in half the trials, then shuffle all positions.
    if seed % 2:
        for i, (parent, a, b) in enumerate(EDGES, 1):
            row = list(tables[i][0])
            row[b] = tables[parent][0][a]
            tables[i][0] = tuple(row)
    if seed % 17 == 0:
        tables[rng.randrange(5)] = []
    for rows in tables:
        rng.shuffle(rows)
    return tuple(map(tuple, tables))


def main(path):
    spec = spec_from_file_location("queue_application", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 2, 17, 91):
        for n in (1, 2, 3, 5, 7, 8):
            verify(*workload.generate(seed, n))
    edge_cases()
    for seed in range(360):
        verify(mutated(seed))
    print("30 generated cases, hand checks and 360 independent trials passed.")


if __name__ == "__main__":
    main(sys.argv[1])
