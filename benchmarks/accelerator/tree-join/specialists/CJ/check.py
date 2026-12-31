"""Check the parcel specialist against bounded Cartesian enumeration."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


EDGES = ((0, 2, 1), (1, 2, 1), (2, 3, 2), (0, 3, 2), (0, 1, 3))
LOW, HIGH = -(2**31), 2**31 - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 6**6
    result = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, score = result.get(label, (0, 0))
            result[label] = count + 1, score + prod(row[0] for row in rows)
    return tuple((s, *result[s]) for s in sorted(result))


def compare(tables, edges=EDGES, group=1):
    expected = oracle(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert actual == expected, (tables, expected, actual)
    return actual


def hand_checks():
    tables = (
        ((2, 7, 10, 0), (-1, 7, 10, 0), (1, 7, 20, 0), (3, 8, 20, 0),
         (5, 7, 10, 0), (8, 7, 10, 4), (9, 7, 999, 0), (1, 9, 10, 0)),
        ((1, 10, -3, 0), (-2, 20, -3, 0)),
        ((2, -3, 0, 5),),
        ((1, 0, 5, 0),),
        ((1, 0, 0, 0), (2, 0, 0, 0)),
        ((2, 0, 0, 7), (-1, 0, 0, 8), (1, 0, 0, 8)),
    )
    assert compare(tables) == ((7, 8, 48), (8, 4, 0))
    assert compare(tuple(t[::-1] for t in tables)) == ((7, 8, 48), (8, 4, 0))
    for i in range(6):
        assert compare(tables[:i] + ((),) + tables[i + 1:]) == ()
    # More than 64 bits of multiplicity. Check by a closed form only.
    repeats = 2048
    common = ((HIGH, 0, 0, 0),) * repeats
    large = (((LOW, 0, 0, 0),) * repeats,) + (common,) * 5
    assert solve(large, EDGES, 1) == ((0, repeats**6, repeats**6 * LOW * HIGH**5),)


def random_tables(seed):
    rng = Random(seed)
    keys = ((0,), (-1, 0, 1), (HIGH, LOW, -17, 0), (3, 97, 12_345, -913))[seed % 4]
    weights = (LOW, -3, -1, 0, 0, 1, 2, HIGH)

    def row():
        return (rng.choice(weights),) + tuple(rng.choice(keys) for _ in range(3))

    # Plant one legal bundle in most cases. Fill remaining slots independently.
    bundle = [row() for _ in range(6)]
    if seed % 5:
        for child, (p, a, b) in enumerate(EDGES, 1):
            old = bundle[child]
            bundle[child] = old[:b] + (bundle[p][a],) + old[b + 1:]
    tables = []
    for i, anchor in enumerate(bundle):
        rows = [anchor]
        for _ in range(rng.randrange(3)):
            rows.append(anchor if rng.randrange(4) == 0 else row())
        rng.shuffle(rows)
        if seed % 17 == 0 and i == (seed // 17) % 6:
            rows.clear()
        tables.append(tuple(rows))
    return tuple(tables)


def main(path):
    spec = spec_from_file_location("parcel_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 2, 19, 137):
        for n in range(1, 7):
            tables, edges, group = workload.generate(seed, n)
            assert edges == EDGES and group == 1
            compare(tables, edges, group)
    # Split up longer adjacent parcel runs without enumerating their product.
    tables, edges, group = workload.generate(3, 192)
    original = solve(tables, edges, group)
    assert original
    mixed = tuple(rows[::2] + rows[1::2] for rows in tables)
    assert solve(mixed, edges, group) == original
    doubled = tuple((s, 2 * count, 2 * score) for s, count, score in original)
    for i, rows in enumerate(mixed):
        copies = mixed[:i] + (rows + rows,) + mixed[i + 1:]
        assert solve(copies, edges, group) == doubled
    hand_checks()
    for seed in range(384):
        compare(random_tables(seed))
    print("30 generated batches, 384 random trials and hand checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
