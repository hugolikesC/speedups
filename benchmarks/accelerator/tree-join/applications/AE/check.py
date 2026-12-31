"""Validate the rental fleet model without enumerating the joined rows."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def lot_counts(catalog, lots, offset, cap):
    # One catalog entry per SKU makes each lot belong to precisely one fit.
    by_sku = {}
    for _, fit, sku, _ in catalog:
        assert offset <= fit % 8 < offset + cap
        assert sku not in by_sku and sku // 4 == fit
        by_sku[sku] = fit
    assert max(Counter(by_sku.values()).values()) <= cap
    assert max(Counter(row[2] for row in lots).values()) <= cap
    assert len({row[1] for row in lots}) == len(lots)
    counts = Counter()
    for _, lot, sku, packs in lots:
        assert lot // 4 == sku and packs > 0
        counts[by_sku[sku]] += 1
    assert set(counts) == set(by_sku.values())
    return counts


def check(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 1
    assert type(edges) is tuple
    assert edges == ((0, 2, 1), (0, 3, 1), (1, 2, 2), (2, 2, 2))
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < 1 << 31 for x in row)
            assert -2 <= row[0] <= 2

    tickets, pads, oils, pad_lots, oil_lots = tables
    assert len(tickets) == n
    pad_count = lot_counts(pads, pad_lots, 0, 4)
    oil_count = lot_counts(oils, oil_lots, 4, 3)
    stations = Counter()
    for _, station, brake, grade in tickets:
        assert station // 8 == brake // 8 == grade // 8
        assert 1 <= pad_count[brake] <= 16 and 1 <= oil_count[grade] <= 9
        stations[station] += pad_count[brake] * oil_count[grade]
    count = sum(stations.values())
    assert n <= count <= 144 * n < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


if __name__ == "__main__":
    for invalid in (0, -1, 8193, True, 1.5):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    for n in (1, 25, 1024, 8192):
        totals = tuple(check(seed, n) for seed in (0, 1, 17, 2026))
        print(n, totals)
    for n in (*range(2, 65), 65, 127, 128, 129):
        check(-7, n)
