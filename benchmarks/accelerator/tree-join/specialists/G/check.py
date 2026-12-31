"""Check the fixed bakery joins against bounded, direct enumeration."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 3, 3), (0, 1, 2), (2, 1, 1), (3, 3, 2), (4, 1, 2))
LO = -(1 << 31)
HI = (1 << 31) - 1


def oracle(tables):
    assert prod(map(len, tables)) <= 120_000
    counts = {}
    weights = {}
    for rows in product(*tables):
        for child, (parent, a, b) in enumerate(EDGES, 1):
            if rows[parent][a] != rows[child][b]:
                break
        else:
            line = rows[0][2]
            counts[line] = counts.get(line, 0) + 1
            weights[line] = weights.get(line, 0) + prod(row[0] for row in rows)
    return tuple((line, counts[line], weights[line]) for line in sorted(counts))


def verify(tables, hand=None):
    expected = oracle(tables)
    if hand is not None:
        assert hand == expected
    for data in (tables, tuple(t[::-1] for t in tables)):
        answer = solve(data, EDGES, 2)
        assert type(answer) is tuple
        assert all(type(row) is tuple and len(row) == 3 and
                   all(type(v) is int for v in row) for row in answer)
        assert answer == expected, (data, answer, expected)


def random_tables(seed):
    rng = Random(seed)
    pool = ((0,), (-2, 1), (LO, -99991, 0, 99991, HI),
            tuple(rng.randint(LO, HI) for _ in range(11)))[seed % 4]
    weights = (LO, -7, -1, 0, 1, 3, HI)
    tables = []
    for i in range(6):
        rows = []
        for j in range(rng.randint(1, 12 if i == 0 else 3)):
            if j and rng.randrange(4) == 0:
                rows.append(rows[0])
                continue
            row = [rng.choice(weights)] + [rng.choice(pool) for _ in range(3)]
            if i and not j and seed % 3:
                p, a, b = EDGES[i - 1]
                row[b] = tables[p][0][a]
            rows.append(tuple(row))
        tables.append(rows)
    if seed % 11 == 0:
        tables[(seed // 11) % 6] = []
    for rows in tables:
        rng.shuffle(rows)
    return tuple(tuple(rows) for rows in tables)


def controls():
    # Exactly one recipe and tray key. Three and four postings straddle
    # the decision boundary. Missing recipes and missing trays both occur.
    postings = ((-3, LO, HI, -8), (0, LO, -1, -8), (1, HI, 0, -8), (2, LO, -1, 9))
    catalog = (
        ((-4, 0, 0, -8), (4, 0, 0, -8)),
        ((2, 17, LO, 11),),
        ((-5, 17, 0, 1),),
        ((7, 3, 1, 0),),
        ((5, 0, 3, 0), (5, 1, 3, 0)),
    )
    for n in (3, 4):
        verify((postings[:n],) + catalog, ((-1, 4, 0), (HI, 4, 0)))
    verify((postings[2:],) + catalog, ())
    for i in range(6):
        tables = (postings,) + catalog
        verify(tables[:i] + ((),) + tables[i + 1:], ())

    for n in (1, 5):
        tables = (((LO, 0, 0, 0),) * n,) + (((HI, 0, 0, 0),) * 2,) * 5
        verify(tables, ((0, 32 * n, 32 * n * LO * HI ** 5),))


def main():
    spec = spec_from_file_location("bakery_application", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 13, 52, 127):
        for n in (1, 4, 8, 12):
            tables, edges, group = workload.generate(seed, n)
            assert len(tables) == 6 and edges == EDGES and group == 2
            verify(tables)
    controls()
    for seed in range(300):
        verify(random_tables(seed))
    print("Passed 16 application cases, 300 randomized cases and hand controls.")


if __name__ == "__main__":
    main()
