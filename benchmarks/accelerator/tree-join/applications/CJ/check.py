"""Validate the park schema and count complete choices by their multiplicities."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check_schema(data, n):
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and len(tables) == 5
    assert len(tables[0]) == n
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 2), (1, 1, 3), (2, 1, 2), (0, 2, 3))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2
    for table, column, limit in zip(tables[1:], (2, 3, 2, 3), (3, 4, 3, 3)):
        frequencies = Counter(row[column] for row in table)
        assert max(frequencies.values()) <= limit


def check_counts(tables):
    observations, routes, turns, markers, reports = tables
    # Weighted zeros still contribute choices to the unweighted count.
    by_spur = Counter(spur for _, _, spur, _ in markers)
    by_route = Counter()
    for _, spur, _, route in turns:
        assert by_spur[spur] > 0
        by_route[route] += by_spur[spur]
    by_site = Counter()
    for _, route, site, _ in routes:
        assert by_route[route] > 0
        by_site[site] += by_route[route]

    by_period = Counter(t for _, _, _, t in reports)
    skies = {}
    total = 0
    for _, site, t, sky in observations:
        assert skies.setdefault(t, sky) == sky
        assert by_site[site] > 0 and by_period[t] > 0
        total += by_site[site] * by_period[t]
    for weight, _, local, t in reports:
        assert weight == int(local == skies[t])

    n = len(observations)
    assert n <= total <= 108 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= total <= 500_000


def main():
    for seed in (0, 1, 17, 481):
        for n in (1, 2, 3, 4, 5, 8, 9, 10, 25, 1024, 8192):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            check_counts(data[0])
    assert generate(0, 25) != generate(1, 25)
    for invalid in (0, 8193, True):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid observation count accepted")
    print("All park workload checks passed")


if __name__ == "__main__":
    main()
