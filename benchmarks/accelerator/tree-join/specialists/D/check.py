"""Check the specialist against independent five-way enumeration."""

import importlib.util
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve

EDGES = ((0, 2, 2), (0, 3, 3), (2, 1, 2), (1, 1, 1))
LOW, HIGH = -(2**31), 2**31 - 1


def oracle(tables):
    assert prod(map(len, tables)) <= 50_000
    scores = {}
    for reading, ref, profile, bench, cert in product(*tables):
        if reading[2] != ref[2] or reading[3] != profile[3]:
            continue
        if profile[1] != bench[2] or ref[1] != cert[1]:
            continue
        value = reading[0] * ref[0] * profile[0] * bench[0] * cert[0]
        scores.setdefault(reading[1], []).append(value)
    return tuple((k, len(v), sum(v)) for k, v in sorted(scores.items()))


def check(tables, edges=EDGES, group=1):
    assert edges == EDGES and group == 1
    expected = oracle(tables)
    got = solve(tables, edges, group)
    assert type(got) is tuple
    assert all(type(t) is tuple and all(type(x) is int for x in t) for t in got)
    assert got == expected, (tables, expected, got)
    return got


def examples():
    readings = ((3, 7, 5, 4), (-3, 7, 5, 4), (1, -1, 5, 4), (2, 8, 5, 9),
                (4, 8, 6, 4), (7, 0, 6, 4), (1, 7, 5, 4), (8, 9, 2, 9))
    references = ((2, 11, 5, 0), (-1, 11, 5, 0), (1, 12, 6, 0), (3, -1, 2, 0))
    profiles = ((4, 2, 0, 4), (-2, 3, 0, 9), (1, 99, 0, 9))
    bench = ((5, 0, 2, 0), (1, 0, 3, 0))
    certificates = ((3, 11, 0, 0), (0, 12, 0, 0))
    tables = (readings, references, profiles, bench, certificates)
    expected = ((-1, 2, 60), (0, 1, 0), (7, 6, 60), (8, 3, -12))
    assert check(tables) == expected
    assert check(tuple(t[::-1] for t in tables)) == expected
    for i in range(5):
        assert check(tables[:i] + ((),) + tables[i + 1:]) == ()

    # All combinations match. Check the closed form without enumerating them.
    repeated = ((LOW, HIGH, HIGH, HIGH),) * 8192
    count = 8192**5
    assert solve((repeated,) * 5, EDGES, 1) == ((HIGH, count, count * LOW**5),)


def random_case(seed):
    rng = Random(seed)
    pool = rng.choice(((0,), (-3, 0, 2), (LOW, -99999, 70003, HIGH),
                       tuple(rng.randint(LOW, HIGH) for _ in range(11))))
    weights = (LOW, -5, -1, 0, 1, 3, HIGH)
    home, trial, probe, lot, meter = (rng.choice(pool) for _ in range(5))
    witness = ((home, trial, probe), (meter, trial, 0), (lot, 0, probe),
               (0, lot, 0), (meter, 0, 0))
    tables = []
    for keys in witness:
        rows = [(rng.choice(weights),) + tuple(rng.choice(pool) for _ in range(3))
                for _ in range(rng.randint(1, 4))]
        if seed % 3:
            rows[0] = (rng.choice(weights),) + keys
        if rng.randrange(4) == 0:
            rows.append(rows[0])
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 13 == 0:
        tables[rng.randrange(5)] = ()
    return tuple(tables)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("audit_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in range(8):
        for size in (1, 3, 7, 11, 16):
            check(*workload.generate(seed, size))
    examples()
    for seed in range(320):
        check(random_case(seed))
    print("Passed 40 application cases, 320 randomized cases and hand checks")
