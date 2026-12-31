"""Check the generated tables and their structural match counts."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 5
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in row)
            assert -2 <= row[0] <= 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < i and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 3), (1, 1, 2), (0, 3, 2), (0, 3, 1))
    assert type(group) is int and group == 1


def count_matches(tables, n):
    pools, catalogue, receipts, methods, bays = tables
    assert len(receipts) == n
    products = {sku: (supplier, family) for _, sku, supplier, family in catalogue}
    assert len(products) == len(catalogue)
    classes = Counter(row[2] for row in pools)
    assert all(1 <= size <= 4 for size in classes.values())
    assert all(family in classes for supplier, family in products.values())
    assert len({(site, family) for _, site, family, _ in pools}) == len(pools)
    pool_ids = {pool for _, _, _, pool in pools}
    assert len(pool_ids) == len(pools)

    lines = Counter()
    shipments = {}
    for _, ticket, sku, day in receipts:
        supplier, family = products[sku]
        assert shipments.setdefault(ticket, (supplier, day)) == (supplier, day)
        lines[family] += 1
    assert len({(ticket, sku) for _, ticket, sku, _ in receipts}) == n

    handling = Counter(row[2] for row in methods)
    storage = Counter(row[1] for row in bays)
    assert set(handling) == set(storage) == pool_ids
    assert all(1 <= x <= 3 for x in handling.values())
    assert all(min(n, 2) <= x <= 5 for x in storage.values())

    # A pool's independent options multiply. A zero weight still contributes
    # one choice to the structural count.
    by_site = Counter()
    for _, site, family, pool in pools:
        by_site[site] += lines[family] * handling[pool] * storage[pool]
    return sum(by_site.values())


def main():
    for seed in (1, 2, 41):
        for n in (1, 2, 3, 5, 23, 24, 25, 48, 129, 1024, 8192):
            result = generate(seed, n)
            validate(result, n)
            assert result == generate(seed, n)
            count = count_matches(result[0], n)
            assert n * min(n, 2) <= count <= 60 * n < 4_000_000
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1_000 <= count <= 500_000
    for invalid in (-1, 0, 8193, True, 1.0):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("All generator checks passed")


if __name__ == "__main__":
    main()
