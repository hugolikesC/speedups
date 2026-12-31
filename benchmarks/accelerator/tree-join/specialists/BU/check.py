"""Bounded Cartesian checks on application D and independent table changes."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 2), (1, 3, 1), (0, 2, 2), (3, 3, 1))
LOW = -(2**31)
HIGH = 2**31 - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 32_768
    totals = {}
    for rows in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if rows[parent][a] != rows[child][b]:
                break
        else:
            bay = rows[0][group]
            n, score = totals.get(bay, (0, 0))
            totals[bay] = n + 1, score + prod(row[0] for row in rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def check(tables, edges=EDGES, group=3):
    assert len(tables) == 5 and edges == EDGES and group == 3
    expected = oracle(tables, edges, group)
    answer = solve(tables, edges, group)
    assert type(answer) is tuple and answer == expected, (tables, expected, answer)
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in answer)
    return answer


def directed():
    tables = (
        ((1, 0, 0, 1), (-1, 0, 0, 1), (2, 0, 0, 0), (2, 1, 0, 2)),
        ((2, 9, 0, 0), (-1, 8, 0, 0), (7, 9, 1, 1)),
        ((3, 0, 5, 1), (0, 0, 6, 2)),
        ((3, 4, 0, 0),),
        ((1, 0, 1, 1),) * 2,
    )
    assert check(tables) == ((0, 8, 36), (1, 16, 0))
    # A late bay outlier restarts only the order aggregation.
    late = tables[0][:3] + ((2, 0, 0, HIGH),)
    assert check((late,) + tables[1:]) == ((0, 8, 36), (1, 16, 0), (HIGH, 8, 36))
    # Only the seed side needs signed serials. Its capacities cancel exactly.
    seeds = ((2, 9, 0, LOW), (-1, 8, 0, LOW))
    treatments = ((3, LOW, 5, 1), (-3, LOW, 6, 2))
    mixed = (tables[0], seeds, treatments, tables[3], tables[4])
    assert check(mixed) == ((0, 8, 0), (1, 16, 0))
    for i in range(5):
        assert check(tables[:i] + ((),) + tables[i + 1:]) == ()

    # On one-cell arrays, -1 would silently alias position zero.
    single = (((LOW, 0, 0, 0),),) * 5
    assert check(single) == ((0, 1, LOW**5),)
    for i, columns in enumerate(((1, 2, 3), (2, 3), (1,), (2, 3), (1,))):
        for col in columns:
            for key in (-1, 1, LOW, HIGH):
                row = list(single[i][0])
                row[col] = key
                check(single[:i] + ((tuple(row),),) + single[i + 1:])


def random_case(seed):
    rng = Random(seed)
    domain = ((0, 1), (0, 0, 1), (-1, 0, 1), (LOW, -8, 0, HIGH), (5, 23, 141))[seed % 5]
    weights = (0, -2, -1, 1, 2, LOW, HIGH)
    tables = []
    for _ in range(5):
        rows = [[rng.choice(weights)] + [rng.choice(domain) for _ in range(3)]
                for _ in range(rng.randint(2, 4))]
        tables.append(rows)
    # Often plant one match, without requiring uniqueness or a fixed order.
    if seed % 3:
        for child, (parent, a, b) in enumerate(EDGES, 1):
            tables[child][0][b] = tables[parent][0][a]
    for rows in tables:
        if rng.randrange(4) == 0:
            rows[-1] = rows[0][:]
        rng.shuffle(rows)
    if seed % 11 == 0:
        tables[rng.randrange(5)] = []
    return tuple(tuple(map(tuple, rows)) for rows in tables)


def main(path):
    spec = spec_from_file_location("nursery_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in range(5):
        for n in (1, 2, 3, 5, 8):
            check(*workload.generate(seed, n))
    directed()
    for seed in range(240):
        check(random_case(seed))


if __name__ == "__main__":
    main(sys.argv[1])
