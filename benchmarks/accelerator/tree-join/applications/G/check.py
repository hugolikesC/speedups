"""Validate the timetable and count matching choices without expanding joins."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 3
    assert batch == generate(seed, n)
    tables, edges, group = batch
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert edges == ((0, 2, 1), (0, 3, 2), (2, 1, 3))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2

    departures, observations, fitments, stock = tables
    assert len(departures) == n
    assert len({(w, s) for _, w, s, _ in observations}) == len(observations)
    assert len({(f, p) for _, p, f, _ in fitments}) == len(fitments)
    assert len({(p, s) for _, s, _, p in stock}) == len(stock)

    route_of = {}
    readings = Counter()
    for crowd, window, stop, load in observations:
        assert crowd == (load >= 65) + (load >= 95)
        assert route_of.setdefault(window, stop // 12) == stop // 12
        readings[window] += 1
    assert max(readings.values()) <= 5

    stores = Counter(part for _, _, _, part in stock)
    parts = Counter(family for _, _, family, _ in fitments)
    assert max(stores.values()) <= 4 and max(parts.values()) <= 6
    supplies = Counter()
    for _, part, family, _ in fitments:
        assert stores[part] > 0
        supplies[family] += stores[part]

    count = 0
    for buses, route, window, family in departures:
        assert buses in (1, 2) and route_of[window] == route
        assert supplies[family] > 0
        count += readings[window] * supplies[family]
    assert n <= count <= 120 * n < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


def main():
    for n in (1, 2, 3, 4, 5, 6, 10, 25, 1024, 8192):
        counts = tuple(validate(seed, n) for seed in (0, 17, 61, 843))
        if n >= 25:
            assert len(set(counts)) > 1
    for n in (0, 8193):
        try:
            generate(10, n)
        except ValueError:
            continue
        raise AssertionError("Invalid row budget was accepted")
    print("Passed shape, repeatability and grouped count checks for 40 inputs.")


if __name__ == "__main__":
    main()
