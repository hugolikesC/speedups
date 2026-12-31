"""Validate the generator and bound cardinality without expanding any join."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(batch, n):
    assert type(batch) is tuple and len(batch) == 3
    tables, edges, group = batch
    assert type(tables) is tuple and len(tables) == 5
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 2
    assert edges == ((0, 1, 2), (1, 1, 3), (0, 1, 1), (0, 2, 3))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert len(tables[0]) == n
    for i, table in enumerate(tables):
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
            if i:
                assert row[0] in (0, 1)


def count_choices(tables):
    stock, fits, models, kits, slots = tables
    n = len(stock)
    models_per_family = Counter(row[3] for row in models)
    families_per_pack = Counter(row[2] for row in fits)
    kits_per_pack = Counter(row[1] for row in kits)
    slots_per_depot = Counter(row[3] for row in slots)
    assert len({(row[1], row[2]) for row in fits}) == len(fits)
    assert families_per_pack.keys() == kits_per_pack.keys()
    assert max(models_per_family.values()) <= 4
    assert max(families_per_pack.values()) <= 5
    assert max(kits_per_pack.values()) <= 3
    assert all(min(2, n) <= k <= 5 for k in slots_per_depot.values())

    # Count the models available through each pack's distinct family links.
    models_per_pack = Counter()
    for _, family, pack, _ in fits:
        assert family in models_per_family
        models_per_pack[pack] += models_per_family[family]

    missing = total = 0
    for _, pack, depot, _ in stock:
        assert depot in slots_per_depot
        if pack not in models_per_pack:
            missing += 1
            continue
        total += models_per_pack[pack] * kits_per_pack[pack] * slots_per_depot[depot]
    assert n // 24 <= missing <= n // 12
    assert min(2, n) * (n - missing) <= total <= 300 * (n - missing)
    return total


def check():
    for n in (1, 2, 3, 4, 5, 6, 25, 1024, 8192):
        counts = set()
        for seed in (0, 17, 61):
            batch = generate(seed, n)
            validate(batch, n)
            assert batch == generate(seed, n)
            count = count_choices(batch[0])
            assert 1 <= count < 4_000_000
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1_000 <= count <= 500_000
            counts.add(count)
        if n >= 1024:
            assert len(counts) > 1
    for invalid in (0, -1, 8193, True, 1.5):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)


if __name__ == "__main__":
    check()
    print("Type, repetition and grouped cardinality checks passed.")
