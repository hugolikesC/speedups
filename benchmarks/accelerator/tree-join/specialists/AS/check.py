"""Cross-check the fixed BQ schema against a bounded Cartesian oracle."""

import os
import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


EDGES = ((0, 1, 2), (1, 1, 3), (0, 1, 1), (0, 2, 3))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def exhaustive(tables, edges, group):
    assert prod(map(len, tables)) <= 65536
    buckets = {}
    for chosen in product(*tables):
        if all(chosen[p][a] == chosen[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = chosen[0][group]
            buckets.setdefault(label, []).append(prod(row[0] for row in chosen))
    return tuple((k, len(weights), sum(weights)) for k, weights in sorted(buckets.items()))


def compare(tables, edges=EDGES, group=2):
    assert (edges, group) == (EDGES, 2) and len(tables) == 5
    expected = exhaustive(tables, edges, group)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in result)
    assert result == expected, (tables, expected, result)
    return result


def examples():
    tables = (
        ((3, LOW, HIGH, 77), (3, LOW, HIGH, 77), (-6, LOW, HIGH, 77),
         (1, LOW, LOW, 0), (7, 9, HIGH, 1), (8, LOW, 0, 1)),
        ((-2, -41, LOW, 0), (-2, -41, LOW, 0), (5, 2, LOW, 1), (6, 8, 9, 0)),
        ((4, 0, 0, -41), (-1, 0, 1, -41), (0, 1, 1, 2)),
        ((3, LOW, 0, 0), (-2, LOW, 1, 0), (0, LOW, 2, 0)),
        ((2, 0, 1, HIGH), (-2, 2, 1, HIGH), (7, 1, 1, LOW)),
    )
    assert compare(tables) == ((LOW, 15, -84), (HIGH, 90, 0))
    for i in range(5):
        assert compare(tables[:i] + ((),) + tables[i + 1:]) == ()
    assert compare(tables[:3] + (((4, 1, 0, 0),),) + tables[4:]) == ()
    same = ((LOW, LOW, LOW, LOW),) * 2
    assert compare((same,) * 5) == ((LOW, 32, -(1 << 160)),)

    # Two packs reuse family 7. The second pack has cancelling kit weights.
    shared = (
        ((2, 5, -100, 0), (-1, 10, -100, 0), (3, 10, 8, 1)),
        ((3, 7, 5, 0), (1, 7, 10, 0), (2, 7, 10, 0), (1, 9, 10, 0)),
        ((2, 1, 0, 7), (1, 2, 0, 7), (5, 7, 0, 9)),
        ((4, 5, 0, 0), (1, 10, 0, 0), (-1, 10, 1, 0)),
        ((6, 0, 0, -100), (7, 0, 0, 8)),
    )
    expected = ((-100, 12, 432), (8, 10, 0))
    assert compare(shared) == expected
    assert compare(tuple(table[::-1] for table in shared)) == expected


def random_tables(seed):
    rng = Random(seed)
    pool = ((0,), (-1, 0, 1), (LOW, -65537, 0, 701, HIGH), None)[seed % 4]

    def key():
        return rng.choice(pool) if pool else rng.randint(LOW, HIGH)

    def draw():
        return rng.choice((LOW, -12, -1, 0, 0, 2, 77, HIGH)), key(), key(), key()

    tables = []
    for i in range(5):
        row = list(draw())
        if i and seed % 3:
            parent, a, b = EDGES[i - 1]
            row[b] = tables[parent][0][a]
        rows = [tuple(row)]
        for _ in range(rng.randrange(4)):
            rows.append(draw() if rng.randrange(3) else rng.choice(rows))
        tables.append(rows)

    for rows in tables:
        rng.shuffle(rows)
    if seed % 13 == 0:
        tables[(seed // 13) % 5].clear()
    return tuple(map(tuple, tables))


def check(path):
    spec = spec_from_file_location("bq_application", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 17, 42):
        for n in (1, 3, 7, 16):
            compare(*workload.generate(seed, n))
    examples()
    for seed in range(400):
        compare(random_tables(seed))
    print("Passed 16 application inputs, hand examples and 400 randomized inputs")


if __name__ == "__main__":
    check(sys.argv[1])
