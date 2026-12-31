"""Check the generated schema and count combinations without expanding them."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert result == generate(seed, n)
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 2
    assert type(edges) is tuple and edges == (
        (0, 1, 1), (1, 2, 1), (1, 3, 1), (3, 2, 1)
    )
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2

    orders, shows, venues, items, variants = tables
    assert len(orders) == n
    venue_ids = {venue for _, venue, _, _ in venues}
    assert len(venue_ids) == len(venues)
    assert all(venue in venue_ids for _, _, venue, _ in shows)
    show_tour = {show: tour for _, show, _, tour in shows}
    sku_tour = {sku: tour for _, tour, sku, _ in items}
    assert len(show_tour) == len(shows)
    assert len(sku_tour) == len(items)
    assert set(show_tour.values()) == set(sku_tour.values())
    assert all(show in show_tour for _, show, _, _ in orders)

    # Count all offers per tour, including zero-weight variants.
    choices = Counter(sku for _, sku, _, _ in variants)
    assert choices.keys() == sku_tour.keys()
    assert all(1 <= k <= 5 for k in choices.values())
    assert all(1 <= k <= 10 for k in Counter(sku_tour.values()).values())
    offers = Counter()
    for sku, tour in sku_tour.items():
        offers[tour] += choices[sku]
    by_outlet = Counter()
    for _, show, outlet, _ in orders:
        by_outlet[outlet] += offers[show_tour[show]]
    count = sum(by_outlet.values())

    # In the opposite direction, count the orders visible to each variant.
    demand = Counter(show_tour[show] for _, show, _, _ in orders)
    assert count == sum(demand[sku_tour[sku]] for _, sku, _, _ in variants)
    assert n * min(n, 4) <= count <= 50 * n < 4_000_000
    return count


def main():
    for bad in (0, -1, 8193, 1.0, True):
        try:
            generate(1, bad)
        except (TypeError, ValueError):
            continue
        raise AssertionError("accepted invalid size")

    for seed in range(120):
        check(seed, 1 + seed % 25)
    for n in (47, 48, 49, 143, 144, 145, 191, 192, 193):
        check(31, n)
    for n in (1, 25, 1024, 8192):
        counts = [check(seed, n) for seed in (0, 1, 2, 37)]
        if n == 1024:
            assert all(1_000 <= count <= 500_000 for count in counts)
        print(n, counts)


if __name__ == "__main__":
    main()
