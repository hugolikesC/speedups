"""Compare the BP specialist with bounded enumeration on independent inputs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 3), (0, 2, 1), (0, 1, 2), (1, 1, 2), (2, 3, 3))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 6**6
    terms = {}
    for choice in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if choice[parent][a] != choice[child][b]:
                break
        else:
            label = choice[0][group]
            terms.setdefault(label, []).append(prod(row[0] for row in choice))
    return tuple((k, len(values), sum(values)) for k, values in sorted(terms.items()))


def check(tables, edges=EDGES, group=3):
    expected = oracle(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    assert all(type(row) is tuple and len(row) == 3 for row in actual)
    assert all(type(value) is int for row in actual for value in row)
    assert actual == expected, (actual, expected, tables)
    return actual


def application(path):
    spec = spec_from_file_location("sample_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 17, 43):
        for n in (1, 3, 5, 6):
            tables, edges, group = workload.generate(seed, n)
            assert edges == EDGES and group == 3
            check(tables, edges, group)


def hand_checks():
    # Duplicate rows and signed weights produce a result beyond 64 bits.
    block = ((LOW, HIGH, HIGH, HIGH),) * 2
    assert check((block,) * 6) == ((HIGH, 64, 1 << 192),)
    for table in range(6):
        inputs = [block] * 6
        inputs[table] = ()
        assert check(tuple(inputs)) == ()

    # Separate projects share a target. Both target and suite keys recur
    # after unrelated rows, and cancellation still leaves positive counts.
    jobs = ((1, 0, -9, HIGH), (2, 0, -9, LOW), (1, 0, -9, HIGH), (-3, 12, -9, 0))
    compilers = ((2, -3, 4, 0), (9, -5, 4, 0))
    modes = ((3, -9, 0, 5), (1, 99, 0, 8), (-1, -9, 1, 5))
    runners = ((1, 7, 0, 7),)
    sdks = ((-2, 0, -3, 0),)
    tests = ((-1, 0, 0, 5), (7, 0, 0, 8), (1, 0, 0, 5))
    tables = (jobs, compilers, modes, runners, sdks, tests)
    assert check(tables) == ((LOW, 4, 0), (HIGH, 8, 0))
    assert check((jobs, compilers, modes, runners, sdks, tests[1:2])) == ()


def random_cases():
    for seed in range(240):
        rng = Random(seed)
        keys = ((-1, 0), (LOW, -7001, 0, 1, HIGH), (7,), (-99, 0, 98))[seed % 4]
        weights = (LOW, -3, -1, 0, 0, 1, 2, HIGH)
        tables = []
        for i in range(6):
            rows = []
            for j in range(rng.randrange(1, 4)):
                if j and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                    continue
                row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
                if i and not j and seed % 3:
                    parent, a, b = EDGES[i - 1]
                    row[b] = tables[parent][0][a]
                rows.append(tuple(row))
            tables.append(rows)
        if seed % 11 == 0:
            tables[rng.randrange(6)] = []
        for rows in tables:
            rng.shuffle(rows)
        check(tuple(tuple(rows) for rows in tables))


if __name__ == "__main__":
    application(sys.argv[1])
    hand_checks()
    random_cases()
    print("16 application cases, hand checks and 240 random trials passed")
