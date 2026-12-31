"""Compare the catering specialist with independent enumeration on tiny inputs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 3), (0, 1, 1), (0, 2, 2), (0, 2, 2), (3, 1, 1))
MIN = -(1 << 31)
MAX = (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 50000
    counts = {}
    totals = {}
    for rows in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if rows[parent][a] != rows[child][b]:
                break
        else:
            key = rows[0][group]
            counts[key] = counts.get(key, 0) + 1
            totals[key] = totals.get(key, 0) + prod(row[0] for row in rows)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def compare(tables, edges, group):
    assert len(tables) == 6 and edges == EDGES and group == 3
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and all(type(x) is int for x in row)
    expected = oracle(tables, edges, group)
    assert actual == expected, (tables, actual, expected)
    return actual


def random_tables(seed):
    rng = Random(seed)
    keys = rng.choice(((0,), (-1, 0, 1), (MIN, -50001, 7, MAX), (-91, 803)))
    weights = (MIN, -7, -1, 0, 0, 1, 8, MAX)
    tables = []
    for i in range(6):
        rows = []
        for _ in range(rng.randint(1, 3)):
            row = [rng.choice(weights)] + [rng.choice(keys) for _ in range(3)]
            rows.append(row)
        if i and seed % 3:
            parent, a, b = EDGES[i - 1]
            rows[0][b] = tables[parent][0][a]
        if rng.randrange(4) == 0:
            rows.append(rows[0])
        tables.append(tuple(map(tuple, rows)))
    if seed % 17 == 0:
        tables[rng.randrange(6)] = ()
    return tuple(tuple(rng.sample(t, len(t))) for t in tables)


def hand_checks():
    tables = (
        ((2, -5, 17, 4), (-2, -5, 17, 4), (0, -5, 17, -100),
         (1, -5, 17, 9), (9, 0, 17, 8), (4, -5, 18, -1)),
        ((2, 5, 0, -5), (-1, 2, 0, -5)),
        ((3, -5, 0, 0), (-1, -5, 0, 0)),
        ((-3, 2, 17, 0), (2, -9, 17, 0), (4, 12, 17, 0), (1, 2, 18, 0)),
        ((-2, 0, 17, 0),) * 2,
        ((1, 2, 0, 0), (1, 2, 0, 0), (-4, -9, 0, 0)),
    )
    assert compare(tables, EDGES, 3) == ((-100, 24, 0), (4, 48, 0), (9, 24, 112))
    for i in range(6):
        assert compare(tables[:i] + ((),) + tables[i + 1:], EDGES, 3) == ()

    # A closed form checks both large counts and scores without enumeration.
    weights = (MIN, MAX, -3, -4, 9, -8)
    copies = 2048
    wide = tuple(((w, -9, -9, -9),) * copies for w in weights)
    count = copies**6
    assert solve(wide, EDGES, 3) == ((-9, count, count * prod(weights)),)


def main(path):
    spec = spec_from_file_location("catering_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 7, 19):
        for n in (1, 2, 3, 5, 8):
            compare(*workload.generate(seed, n))
    for seed in range(384):
        compare(random_tables(seed), EDGES, 3)
    hand_checks()
    print("20 supplied cases, 384 randomized cases and hand checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
