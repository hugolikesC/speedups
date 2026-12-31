"""Exercise both stock reductions against small exhaustive joins."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 2, 1), (0, 3, 1), (1, 2, 2), (2, 2, 2))


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 32_768
    results = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = choice[0][group]
            count, total = results.get(label, (0, 0))
            results[label] = count + 1, total + prod(row[0] for row in choice)
    return tuple((label, *results[label]) for label in sorted(results))


def check(tables, edges=EDGES, group=1):
    expected = oracle(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert actual == expected, (tables, actual, expected)
    return actual


def hand_checks():
    tables = (
        ((2, 5, -4, 9), (-2, 5, -4, 9), (1, -12, 301, 9),
         (0, 0, -4, 9), (10, 40, 555, 9)),
        ((2, -4, 7, 1), (2, -4, 7, 1), (-1, 301, 7, 2), (3, 555, 8, 3)),
        ((3, 9, -7, 0),),
        ((2, 1, 7, 1), (-1, 2, 7, 1), (0, 3, 7, 1), (1, 4, 99, 0)),
        ((-1, 1, -7, 4), (2, 2, -7, 1)),
    )
    assert check(tables) == ((-12, 6, -3), (0, 12, 0), (5, 24, 0))
    for i in range(5):
        assert check(tables[:i] + ((),) + tables[i + 1:]) == ()
    lo = -(1 << 31)
    single = (((lo, lo, lo, lo),),) * 5
    assert check(single) == ((lo, 1, lo**5),)
    assert check(single[:-1] + (((3, 2, 0, 4),),)) == ()
    assert check(tables) == ((-12, 6, -3), (0, 12, 0), (5, 24, 0))

    # One unmatched lot makes the lot and product counts equal. This selects
    # the unique-SKU path while leaving all matches unchanged.
    small = (
        ((3, 99, 7, 4), (2, -1, 8, 4), (-2, 6, 9, 4)),
        ((2, 7, 5, 0), (-1, 8, -20, 0), (1, 9, 45, 0)),
        ((1, 4, 7, 0),),
        ((4, 1, 5, 0), (-3, 2, -20, 0)),
        ((2, 1, 7, 0),),
    )
    extra = small[:3] + (small[3] + ((7, 3, 999, 0),), small[4])
    assert check(small) == check(extra) == ((-1, 1, 12), (99, 1, 48))


def varied(seed):
    rng = Random(seed)
    keys = (
        (-1, 0, 1),
        (-2**31, -937, 13, 2**31 - 1),
        (5,),
        (11, 782, 12_000, -4_000, 519_000, 1_500_001),
    )[seed % 4]
    weights = (-2**31, -3, -1, 0, 1, 3, 2**31 - 1)

    def row():
        return (rng.choice(weights), *(rng.choice(keys) for _ in range(3)))

    tables = [[row() for _ in range(rng.randrange(1, 5))] for _ in range(5)]
    if seed % 3:
        # Plant a complete choice before shuffling the physical rows.
        for child, (parent, a, b) in enumerate(EDGES, 1):
            first = tables[child][0]
            tables[child][0] = first[:b] + (tables[parent][0][a],) + first[b + 1:]
    if seed % 7 == 0:
        tables[1].append(tables[1][0])
        tables[3].append(tables[3][0])
    if seed % 13 == 0:
        tables[seed % 5].clear()
    for table in tables:
        rng.shuffle(table)
    return tuple(map(tuple, tables))


def main():
    spec = spec_from_file_location("application", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    hand_checks()
    for seed in (2, 37, 107):
        for size in (1, 2, 4, 6, 8):
            check(*workload.generate(seed, size))
    for seed in range(240):
        check(varied(seed))
    print("Hand checks, 15 application cases and 240 varied trials passed")


if __name__ == "__main__":
    main()
