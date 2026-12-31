"""Check the workload contract without constructing any joined rows."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def verify_schema(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 6
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 3, 1), (0, 2, 2), (0, 1, 3), (1, 3, 2), (2, 1, 1))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2


def check_counts(tables, n):
    pages, placements, translations, routes, layouts, markets = tables
    page_ids = {page for _, page, _, _ in pages}
    assert len(page_ids) == len(pages)
    route_count = Counter(row[3] for row in routes)
    assert len(routes) == n and set(route_count) == page_ids
    assert max(route_count.values()) <= 2

    layouts_per_menu = Counter(row[2] for row in layouts)
    markets_per_language = Counter(row[1] for row in markets)
    assert max(layouts_per_menu.values()) <= 3
    assert max(markets_per_language.values()) <= 3
    assert max(Counter(row[1] for row in placements).values()) <= 3
    assert max(Counter(row[2] for row in translations).values()) <= 5

    screens = Counter()
    destinations = Counter()
    for _, category, _, menu in placements:
        assert layouts_per_menu[menu] > 0
        screens[category] += layouts_per_menu[menu]
    for _, language, bundle, _ in translations:
        destinations[bundle] += markets_per_language[language]

    counts = Counter()
    for _, page, bundle, category in pages:
        assert 1 <= screens[category] <= 9
        assert 1 <= destinations[bundle] <= 15
        counts[category] += route_count[page] * screens[category] * destinations[bundle]
    total = sum(counts.values())
    assert n <= total <= 135 * n < 4000000
    if n == 1024:
        assert 1000 <= total <= 500000


def main():
    for n in (*range(1, 33), 89, 257, 1024, 8192):
        for seed in (0, 1, 2, 71, 4153):
            result = generate(seed, n)
            verify_schema(result, n)
            check_counts(result[0], n)
            assert generate(seed, n) == result
    for n in (-1, 0, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    assert generate(1, 25) != generate(2, 25)


if __name__ == "__main__":
    main()
