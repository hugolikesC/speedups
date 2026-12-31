"""Check catalog structure and cardinality without expanding any join."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def validate(dataset, n):
    assert type(dataset) is tuple and len(dataset) == 3
    tables, edges, group = dataset
    assert type(tables) is tuple and len(tables) == 6
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 2
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 3), (0, 3, 1), (2, 2, 2), (3, 1, 2), (3, 1, 3))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2


def check_counts(tables, n):
    lots, samples, checks, approvals, benches, inspectors = tables
    assert len(samples) == n
    assert tuple(row[1] for row in lots) == tuple(range(len(lots)))
    pieces = Counter(row[3] for row in samples)
    assert set(pieces) == set(range(len(lots))) and max(pieces.values()) <= 6

    equipment = Counter(row[2] for row in benches)
    staff = Counter(row[3] for row in inspectors)
    assert equipment.keys() == staff.keys()
    assert max(equipment.values()) <= 3 and max(staff.values()) <= 3
    assert len({(r[1], r[2]) for r in approvals}) == len(approvals)
    assert len({(r[1], r[2]) for r in checks}) == len(checks)
    assert max(Counter(r[2] for r in approvals).values()) <= 3
    assert max(Counter(r[1] for r in checks).values()) <= 4

    by_method = Counter()
    for _, station, method, _ in approvals:
        assert station in equipment
        by_method[method] += equipment[station] * staff[station]
    by_product = Counter()
    for _, product, method, _ in checks:
        assert method in by_method
        by_product[product] += by_method[method]

    total = 0
    for _, lot, _, product in lots:
        assert 1 <= by_product[product] <= 108
        total += pieces[lot] * by_product[product]
    assert n <= total <= 108 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= total <= 500_000


def check():
    seeds = (1, 2, 73, 109)
    for seed in seeds:
        for n in (1, 2, 5, 11, 25, 1024, 8192):
            dataset = generate(seed, n)
            validate(dataset, n)
            assert dataset == generate(seed, n)
            check_counts(dataset[0], n)
    assert len({generate(seed, 25) for seed in seeds}) == len(seeds)
    for n in (0, -1, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("Invalid specimen count accepted")


if __name__ == "__main__":
    check()
