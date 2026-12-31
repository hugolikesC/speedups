"""Bounded exhaustive checks against the supplied application and new data."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 2, 1), (0, 3, 3), (1, 3, 2), (2, 2, 1), (2, 2, 3))
LOW, HIGH = -(2**31), 2**31 - 1


def oracle(tables, edges, group):
    assert prod(max(1, len(t)) for t in tables) <= 50000
    groups = {}
    for rows in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if rows[parent][a] != rows[child][b]:
                break
        else:
            groups.setdefault(rows[0][group], []).append(prod(r[0] for r in rows))
    return tuple((d, len(ws), sum(ws)) for d, ws in sorted(groups.items()))


def check(tables, edges=EDGES, group=1, expected=None):
    assert len(tables) == 6 and edges == EDGES and group == 1
    reference = oracle(tables, edges, group)
    if expected is not None:
        assert expected == reference
    result = solve(tables, edges, group)
    assert type(result) is tuple
    assert all(type(t) is tuple and all(type(x) is int for x in t) for t in result)
    assert result == reference, (result, reference)


def hand_examples():
    tables = (
        ((2, LOW, -99, 42), (2, LOW, -99, 42), (-3, 7, -99, 42),
         (0, HIGH, -99, 42), (5, 8, -99, -1), (1, 3, 88, 42)),
        ((3, -99, 0, 5), (1, -99, 1, 5)),
        ((2, 1, -7, 42),),
        ((-4, 1, 5, 0), (-4, 1, 5, 0), (9, 0, 115, 0)),
        ((1, -7, 0, 0), (3, -7, 0, 0)),
        ((-1, 99, 0, -7), (4, 0, 0, -7)),
    )
    check(tables, expected=((LOW, 32, -3072), (7, 16, 2304), (HIGH, 16, 0)))
    # Reverse the smaller side of the fitting join and cancel its credit.
    cancelled = tables[:4] + (tables[4] + ((-4, -7, 0, 0),), tables[5])
    check(cancelled, expected=((LOW, 48, 0), (7, 24, 0), (HIGH, 24, 0)))
    check(tables[:5] + (((9, 0, 0, 7),),), expected=())
    check((((LOW, 0, 0, 0),) * 2,) * 6, expected=((0, 64, 64 * LOW**6),))
    for i in range(6):
        check(tables[:i] + ((),) + tables[i + 1:], expected=())


def random_tables(seed):
    rng = Random(seed)
    keys = ((-5,), (0, 1), (-101, 0, 903), (LOW, HIGH, -1, 2), ())[seed % 5]
    weights = (LOW, -13, -1, 0, 1, 9, HIGH)
    tables = []
    for child in range(6):
        rows = []
        for j in range(rng.randint(1, 4)):
            if j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [rng.choice(weights)]
            row.extend(rng.choice(keys) if keys else rng.randint(LOW, HIGH)
                       for _ in range(3))
            if child and not j and seed % 3:
                parent, a, b = EDGES[child - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(rows)
    if seed % 13 == 0:
        tables[(seed // 13) % 6] = []
    for table in tables:
        rng.shuffle(table)
    return tuple(map(tuple, tables))


def main():
    spec = spec_from_file_location("paint_workload", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (5, 167, 8803, 44021):
        for n in (1, 4, 9, 15):
            check(*workload.generate(seed, n))
    hand_examples()
    for seed in range(240):
        check(random_tables(seed))
    print("16 application cases, hand examples and 240 random cases passed")


if __name__ == "__main__":
    main()
