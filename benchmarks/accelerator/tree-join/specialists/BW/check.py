"""Compare route statistics with direct enumeration of small four-way joins."""

import importlib.util
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 2, 1), (0, 3, 2), (2, 1, 3))
LOW = -(2**31)
HIGH = 2**31 - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 10000
    counts = {}
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[i][b] for i, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            counts[label] = counts.get(label, 0) + 1
            totals[label] = totals.get(label, 0) + prod(row[0] for row in rows)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def check(tables, edges=EDGES, group=1):
    assert edges == EDGES and group == 1 and len(tables) == 4
    expected = oracle(tables, edges, group)
    received = solve(tables, edges, group)
    assert type(received) is tuple
    for row in received:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
    assert received == expected, (tables, expected, received)
    return received


def random_tables(seed):
    rng = Random(seed)
    keys = ((LOW, -60001, -1, 0, 1, 80000001, HIGH),
            (-3, -3, -3, 2), (0,), tuple(range(-8, 8)))[seed % 4]
    weights = (LOW, -301, -1, 0, 1, 205, HIGH)
    tables = []
    for i in range(4):
        table = []
        for _ in range(rng.randint(1, 4)):
            if table and rng.randrange(4) == 0:
                table.append(table[0].copy())
            else:
                table.append([rng.choice(weights)] + [rng.choice(keys) for _ in range(3)])
        tables.append(table)
    # Plant a complete match in some trials without requiring other keys
    # in those trials to have a partner.
    if seed % 3:
        for child, (parent, a, b) in enumerate(EDGES, 1):
            tables[child][0][b] = tables[parent][0][a]
    if seed % 11 == 0:
        tables[(seed // 11) % 4] = []
    for table in tables:
        rng.shuffle(table)
    return tuple(tuple(map(tuple, table)) for table in tables)


def hand_checks():
    departures = ((LOW, HIGH, 0, LOW),) * 2 + ((0, LOW, 0, LOW), (3, 7, 1, LOW))
    observations = ((LOW, 0, 9, 1),) * 3
    fitments = ((LOW, HIGH, LOW, 7),) * 2
    stock = ((LOW, 0, 9, HIGH),) * 2
    tables = departures, observations, fitments, stock
    assert check(tables) == ((LOW, 12, 0), (HIGH, 24, 24 * 2**124))
    cancelled = ((5, 0, 9, HIGH), (-5, 3, 1, HIGH))
    assert check(tables[:3] + (cancelled,)) == ((LOW, 12, 0), (HIGH, 24, 0))
    assert check(tables[:3] + (((1, 0, 0, -1),),)) == ()
    # Missing either key in midstream must not drop or replay a later match.
    for gap in ((1, 3, 1, LOW), (1, 3, 0, 42)):
        mixed = departures[:1] + (gap, gap) + departures[1:]
        assert check((mixed,) + tables[1:]) == ((LOW, 12, 0), (HIGH, 24, 24 * 2**124))
    for i in range(4):
        assert check(tables[:i] + ((),) + tables[i + 1:]) == ()
    assert check(tables) == ((LOW, 12, 0), (HIGH, 24, 24 * 2**124))


def main():
    spec = importlib.util.spec_from_file_location("workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 2, 17, 89):
        for size in (1, 2, 4, 7, 12, 15):
            check(*workload.generate(seed, size))
    hand_checks()
    for seed in range(360):
        check(random_tables(seed))
    print("Passed 30 application inputs, hand checks and 360 randomized inputs.")


if __name__ == "__main__":
    main()
