"""Validate the schema and count combinations without expanding the join."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 3
    tables, edges, group = case
    assert case == generate(seed, n)
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    assert type(edges) is tuple and edges == ((0, 1, 2), (0, 1, 3), (2, 1, 2))
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    assert type(group) is int and group == 2

    baskets, payments, items, labels = tables
    stores = {basket: store for _, basket, store, _ in baskets}
    assert len(stores) == len(baskets) and len(items) == n
    assert all(direction in (-1, 1) for direction, *_ in baskets)
    tenders = Counter()
    captures = Counter()
    for sign, _, basket, event in payments:
        assert (sign, event) in ((1, 1), (0, 0), (-1, 2))
        tenders[basket] += 1
        captures[basket] += sign
    assert tenders.keys() == stores.keys()
    assert all(1 <= size <= 3 for size in tenders.values())
    assert all(balance in (1, 2) for balance in captures.values())

    owners = {}
    lines = Counter()
    for units, parcel, _, basket in items:
        assert units in (1, 2) and basket in stores
        assert owners.setdefault(parcel, basket) == basket
        lines[parcel] += 1
    assert set(owners.values()) == set(stores)
    events = Counter()
    active = Counter()
    for sign, event, parcel, _ in labels:
        assert (sign, event) in ((1, 1), (0, 0), (-1, 2))
        events[parcel] += 1
        active[parcel] += sign
    assert events.keys() == owners.keys()
    assert all(size in (1, 2) for size in events.values())
    assert all(balance in (0, 1) for balance in active.values())

    # All lines in a parcel have the same owner and share its payment events.
    by_store = Counter()
    for parcel, line_count in lines.items():
        basket = owners[parcel]
        by_store[stores[basket]] += line_count * events[parcel] * tenders[basket]
    assert set(by_store) == set(stores.values())
    total = sum(by_store.values())
    assert n <= total <= 6 * n < 4_000_000
    if n == 1024:
        assert 1000 <= total <= 500_000
    return total


def main():
    for n in (1, 2, 3, 4, 7, 8, 25, 1024, 8192):
        totals = tuple(check(seed, n) for seed in (1, 2, 19, 73))
        print(n, totals)
    for n in (0, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")


if __name__ == "__main__":
    main()
