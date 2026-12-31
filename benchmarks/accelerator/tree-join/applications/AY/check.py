"""Check table shape, local routing constraints and grouped route counts."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def route_count(tables):
    jobs, recipes, workers, bins, exits = tables
    workers_per_profile = Counter(row[1] for row in workers)
    trays_per_device = Counter(row[3] for row in exits)
    bins_per_stock = Counter(row[1] for row in bins)
    recipes_per_format = Counter(row[2] for row in recipes)
    assert max(workers_per_profile.values()) <= 4
    assert max(trays_per_device.values()) <= 3
    assert max(bins_per_stock.values()) <= 5
    assert max(recipes_per_format.values()) <= 2

    paths_per_stock = Counter()
    for _, stock, device, _ in bins:
        assert stock // 100 == device // 100 and trays_per_device[device]
        paths_per_stock[stock] += trays_per_device[device]

    routes_per_format = Counter()
    for sheets, profile, layout, stock in recipes:
        assert sheets in (1, 2) and layout // 100 == stock // 100
        assert workers_per_profile[profile] and paths_per_stock[stock]
        routes_per_format[layout] += workers_per_profile[profile] * paths_per_stock[stock]
    assert max(routes_per_format.values()) <= 120

    jobs_per_format = Counter()
    for _, queue, layout, _ in jobs:
        assert queue // 100 == layout // 100 and routes_per_format[layout]
        jobs_per_format[layout] += 1
    return sum(num * routes_per_format[f] for f, num in jobs_per_format.items())


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 1
    assert edges == ((0, 2, 2), (1, 1, 1), (1, 3, 1), (3, 2, 3))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2
    assert result == generate(seed, n)
    count = route_count(tables)
    assert n <= count <= 120 * n < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000


if __name__ == "__main__":
    for seed in (0, 1, 2, 37):
        for n in (1, 2, 5, 12, 25, 100, 101, 1024, 8192):
            check(seed, n)
    assert generate(1, 25) != generate(2, 25)
