"""Compare the specialist with bounded enumeration on the requested schema."""

import importlib.util
import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve

EDGES = ((0, 1, 2), (0, 1, 3), (2, 1, 2))
LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def check(tables, edges=EDGES, group=2, expected=None):
    assert len(tables) == 4 and edges == EDGES and group == 2
    assert prod(map(len, tables)) <= 65536
    matches = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            matches.setdefault(label, []).append(prod(row[0] for row in rows))
    oracle = tuple((k, len(v), sum(v)) for k, v in sorted(matches.items()))
    if expected is not None:
        assert oracle == expected, (oracle, expected)
    answer = solve(tables, edges, group)
    assert type(answer) is tuple
    for entry in answer:
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(x) is int for x in entry)
    assert answer == oracle, (tables, answer, oracle)


def examples():
    baskets = ((2, -7, HIGH, 3), (-3, -7, LOW, 1), (-3, -7, LOW, 1),
               (0, 4, 0, 0), (1, 100, 55, 6), (4, -12, 7, 3))
    payments = ((-2, 8, -7, 6), (5, 9, -7, 2), (3, 5, 4, 0), (1, 9, -12, 2))
    labels = ((-4, 1, 12, 0), (2, 9, 12, 1), (2, 9, 15, 2), (2, 9, 15, 2))
    items = ((10, 12, 9, -7), (4, -8, 9, -7), (8, 15, 8, 100),
             (-7, 12, 8, 4), (6, 15, 2, -7), (7, -8, 3, -12))
    # Change which missing key occurs first, preserving the same valid lines.
    for i in range(len(items)):
        lines = items[i:] + items[:i]
        check((baskets, payments, lines, labels),
              expected=((LOW, 16, -72), (0, 2, 0), (HIGH, 8, 24)))
    check((baskets, payments, items[1:3], labels), expected=())

    row = (LOW, LOW, LOW, LOW)
    all_equal = ((row, row),) * 4
    check(all_equal, expected=((LOW, 16, 16 * LOW ** 4),))
    cancels = ((5, 1, LOW, 2), (-5, 3, LOW, 0))
    for i in range(4):
        check(all_equal[:i] + ((),) + all_equal[i + 1:], expected=())
        if i in (1, 3):
            check(all_equal[:i] + (cancels,) + all_equal[i + 1:], expected=((LOW, 16, 0),))


def arbitrary(seed):
    rng = Random(seed)
    if seed % 3 == 0:
        keys = (LOW, HIGH, -1, -2, 0)
    elif seed % 3 == 1:
        keys = tuple(rng.randint(LOW, HIGH) for _ in range(6))
    else:
        keys = (1, 1, 1, 9)
    weights = (LOW, HIGH, 0, 0, -3, 5, -1, 1)
    basket, parcel = rng.choice(keys), rng.choice(keys)
    links = ({1: basket}, {2: basket}, {1: parcel, 3: basket}, {2: parcel})
    tables = []
    for i, fixed in enumerate(links):
        rows = []
        for j in range(rng.randint(1, 5)):
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            if j == 0 and seed % 5:
                for column, key in fixed.items():
                    row[column] = key
            rows.append(tuple(row))
        if rng.randrange(3) == 0:
            rows.append(rows[0])
        rng.shuffle(rows)
        if seed % 11 == 0 and i == seed % 4:
            rows.clear()
        tables.append(tuple(rows))
    check(tuple(tables))


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("bt_application", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 3, 7):
        for n in (1, 3, 4, 8, 16, 24):
            check(*workload.generate(seed, n))
    examples()
    for seed in range(256):
        arbitrary(seed)
