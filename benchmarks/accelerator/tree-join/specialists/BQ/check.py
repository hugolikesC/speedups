"""Check the specialist against a bounded Cartesian-product oracle."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 1), (1, 2, 3), (2, 1, 2), (0, 2, 2))
LO, HI = -(2**31), 2**31 - 1


def oracle(tables, edges, group):
    assert prod(max(1, len(t)) for t in tables) <= 20_000
    groups = {}
    for rows in product(*tables):
        if any(rows[p][a] != rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = rows[0][group]
        count, points = groups.get(label, (0, 0))
        groups[label] = count + 1, points + prod(row[0] for row in rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def compare(tables, edges=EDGES, group=3, expected=None):
    assert edges == EDGES and group == 3
    reference = oracle(tables, edges, group)
    if expected is not None:
        assert reference == expected
    for data in (tables, tuple(tuple(reversed(t)) for t in tables)):
        actual = solve(data, edges, group)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
        assert actual == reference, (data, actual, reference)


def examples():
    # Separated lines, repeated roots and a duplicate edition whose last
    # occurrence has no contributor. The high shop's postings cancel.
    tables = (
        ((-2, LO, 42, HI), (3, 7, -5, LO), (3, 7, -5, LO),
         (1, LO, -5, 0), (7, LO, 99, 7), (1, 60, -5, 7)),
        ((2, LO, 55, 0), (-1, 7, 55, 0), (4, LO, 77, 1),
         (10, LO, 90, 0), (2, 7, 55, 0), (0, LO, 55, 1)),
        ((3, 11, 0, 55), (-1, 12, 0, 55), (5, 13, 1, 77), (3, 88, 0, 55)),
        ((4, 1, 11, 0), (-1, 2, 11, 1), (-2, 2, 12, 0), (0, 3, 13, 0)),
        ((2, 0, 42, 0), (-2, 1, 42, 0), (-3, 0, -5, 0)),
    )
    compare(tables, expected=((LO, 12, -198), (0, 7, -66), (HI, 14, 0)))
    for i in range(5):
        compare(tables[:i] + ((),) + tables[i + 1:], expected=())
    # Unique edition keys with one missing title and a real zero-valued credit.
    unique = (
        ((-3, -7, -8, -9),),
        ((-4, -7, HI, 0), (2, -7, LO, 0)),
        ((-2, 0, 0, HI), (2, 2, 0, LO)),
        ((0, 21, 0, 0),),
        ((HI, 0, -8, 0),),
    )
    compare(unique, expected=((-9, 1, 0),))
    compare(unique[:3] + (((1, 21, 77, 0),),) + unique[4:], expected=())
    repeats = (((LO, 0, 0, 0),) * 2,) * 5
    compare(repeats, expected=((0, 32, 32 * LO**5),))


def tiny(seed):
    rng = Random(seed)
    keys = rng.choice(((0,), (-1, 1), (LO, -701, 0, 93, HI), tuple(range(8))))
    weights = (LO, -4, -1, 0, 1, 6, HI)
    tables = []
    for _ in range(5):
        table = []
        for _ in range(rng.randint(1, 4)):
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            table.append(row)
        tables.append(table)
    if seed % 3:
        for c, (p, a, b) in enumerate(EDGES, 1):
            tables[c][0][b] = tables[p][0][a]
    for table in tables:
        if len(table) > 1 and rng.randrange(4) == 0:
            table[-1] = table[0].copy()
        rng.shuffle(table)
    if seed % 17 == 0:
        tables[(seed // 17) % 5] = []
    return tuple(tuple(map(tuple, t)) for t in tables)


def check(path):
    spec = spec_from_file_location("bookshop_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 3):
        for n in (1, 5, 8, 10):
            compare(*workload.generate(seed, n))
    examples()
    for seed in range(240):
        compare(tiny(seed))
    print("Application, hand cases and 240 seeded trials passed in both row orders.")


if __name__ == "__main__":
    check(sys.argv[1])
