"""Validate the generated tables and count routes using key frequencies."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_case(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 3
    assert case == generate(seed, n)
    tables, edges, group = case
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    assert type(group) is int and group == 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 2), (0, 3, 3), (2, 1, 3), (3, 2, 1))

    lines, bins, finishes, bids, suppliers = tables
    assert len(lines) == n == len({(kit, part) for _, part, kit, _ in lines})
    assert all(units in (1, 2) for units, *_ in lines)
    assert len(bins) == len({row[1] for row in bins})
    assert all(row[0] in (-1, 0, 1) for row in bins)
    assert len(finishes) == len({(row[1], row[3]) for row in finishes})
    assert len(bids) == len({(row[2], row[3]) for row in bids})
    assert all(row[0] in (0, 1) for row in suppliers)
    assert all(row[0] == 1 for table in (finishes, bids) for row in table)

    # Every bid joins exactly one supplier, including suspended suppliers.
    supplier_ids = {row[1] for row in suppliers}
    assert len(supplier_ids) == len(suppliers)
    assert all(row[2] in supplier_ids for row in bids)
    bids_per_finish = Counter(row[3] for row in bids)
    offers = Counter()
    for _, treatment, _, rule in finishes:
        assert 1 <= bids_per_finish[treatment] <= 4
        offers[rule] += bids_per_finish[treatment]

    # Bins and qualifying offers are independent choices for each kit line.
    locations = Counter(row[2] for row in bins)
    total = 0
    for _, part, _, rule in lines:
        assert 1 <= locations[part] <= 3 and 1 <= offers[rule] <= 16
        total += locations[part] * offers[rule]
    assert n <= total <= 48 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= total <= 500_000


if __name__ == "__main__":
    for seed in (3, 41, 806, 10233):
        for n in (1, 2, 5, 9, 16, 25, 31, 49, 1024, 8192):
            check_case(seed, n)
    for n in (0, 8193, False):
        try:
            generate(3, n)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("All generator checks passed")
