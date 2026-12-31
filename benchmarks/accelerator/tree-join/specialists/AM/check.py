"""Compare the specialist to a bounded join over physical row choices."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 2, 3), (1, 1, 1), (0, 1, 2), (0, 3, 2), (0, 2, 1))
LOW, HIGH = -(2**31), 2**31 - 1


def oracle(tables, edges, group):
    assert prod(max(1, len(t)) for t in tables) <= 50_000
    totals = {}
    for choice in product(*tables):
        for i, (p, a, b) in enumerate(edges, 1):
            if choice[p][a] != choice[i][b]:
                break
        else:
            k = choice[0][group]
            count, total = totals.get(k, (0, 0))
            totals[k] = count + 1, total + prod(row[0] for row in choice)
    return tuple((k, *totals[k]) for k in sorted(totals))


def verify(tables, edges=EDGES, group=2, expected=None):
    assert len(tables) == 6 and edges == EDGES and group == 2
    reference = oracle(tables, edges, group)
    if expected is not None:
        assert reference == expected, (reference, expected)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    assert all(type(row) is tuple and len(row) == 3 for row in result)
    assert all(type(v) is int for row in result for v in row)
    assert result == reference, (tables, result, reference)
    assert solve(tuple(t[::-1] for t in tables), edges, group) == reference


def examples():
    tables = (
        ((2, 10, -8, 20), (-2, 10, -8, 20), (-1, 10, 5, 20),
         (1, 99, -8, 20), (0, 10, 8, 20), (1, 10, -8, 99)),
        ((3, 17, 0, -8), (3, 17, 0, -8), (-2, 17, 0, 5),
         (2, 99, 0, -8), (4, 17, 1, 8)),
        ((1, 17, 3, 0), (-3, 17, 4, 0)),
        ((1, 1, 10, 0), (2, 2, 10, 0)),
        ((2, 0, 20, 0),),
        ((1, -8, 3, 0), (1, -8, 3, 0), (1, 5, 4, 0), (1, 8, 2, 0)),
    )
    verify(tables, expected=((-8, 32, 0), (5, 4, -24), (8, 4, 0)))
    for i in range(6):
        verify(tables[:i] + ((),) + tables[i + 1:], expected=())
    # Remove a label's outlets without removing its venues.
    verify(tables[:-1] + (tables[-1][:2],), expected=((-8, 32, 0),))
    huge = tuple(((w, LOW, LOW, LOW),) * 2 for w in (LOW,) + (HIGH,) * 5)
    verify(huge, expected=((LOW, 64, 64 * LOW * HIGH**5),))


def variant(seed):
    rng = Random(seed)
    domains = ((0,), (0, 1, 2), (-2, -1, 0, 1), (LOW, -70001, 9, HIGH),
               (rng.randint(LOW, HIGH), rng.randint(LOW, HIGH)))
    domain = domains[seed % len(domains)]
    tables = []
    for i in range(6):
        rows = []
        for j in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            weight = rng.choice((LOW, -5, -1, 0, 0, 1, 2, HIGH))
            row = [weight] + [rng.choice(domain) for _ in range(3)]
            if i and j == 0 and seed % 3:
                parent, a, b = EDGES[i - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(rows)
    if seed % 17 == 0:
        tables[(seed // 17) % 6] = []
    for rows in tables:
        rng.shuffle(rows)
    return tuple(map(tuple, tables))


def check(path):
    spec = spec_from_file_location("broadcast_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 37):
        for n in (1, 2, 5, 6):
            verify(*workload.generate(seed, n))
    examples()
    for seed in range(300):
        verify(variant(seed))
    print("12 generated cases, hand examples and 300 random variants passed.")


if __name__ == "__main__":
    check(sys.argv[1])
