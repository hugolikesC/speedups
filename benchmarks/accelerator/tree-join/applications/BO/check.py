"""Validate the fixture data and count plans from their option frequencies."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def frequencies(rows, column, owners, cap):
    counts = Counter(row[column] for row in rows)
    assert set(counts) == set(owners)
    assert all(1 <= count <= cap for count in counts.values())
    return counts


def plan_count(tables):
    fixtures, venues, cameras, home, away, outlets = tables
    categories = {row[2] for row in fixtures}
    sites = {row[1] for row in venues}
    assert len(sites) == len(venues)
    frequencies(venues, 3, categories, 4)
    kits = frequencies(cameras, 1, sites, 3)
    hosts = frequencies(home, 2, (row[1] for row in fixtures), 3)
    guests = frequencies(away, 2, (row[3] for row in fixtures), 3)
    channels = frequencies(outlets, 1, categories, 2)

    setups = Counter()
    for _, site, _, category in venues:
        setups[category] += kits[site]

    active = set()
    scheduled = set()
    by_category = Counter()
    for units, h, category, a in fixtures:
        assert h != a and abs(units) in (1, 2)
        booking = (abs(units), h, category, a)
        if units > 0:
            assert (h, a) not in scheduled
            scheduled.add((h, a))
            active.add(booking)
        else:
            assert booking in active
            active.remove(booking)
        ways = setups[category] * hosts[h] * guests[a] * channels[category]
        assert 1 <= ways <= 216
        by_category[category] += ways
    assert set(by_category) == categories
    return sum(by_category.values())


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 2
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 3), (1, 1, 1), (0, 1, 2), (0, 3, 2), (0, 2, 1))
    assert len(tables[0]) == n
    assert result == generate(seed, n)
    count = plan_count(tables)
    assert n <= count <= 216 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


if __name__ == "__main__":
    for n in (1, 2, 3, 8, 25, 1024, 8192):
        counts = tuple(check(seed, n) for seed in (0, 1, 17, 211))
        if n == 1:
            assert counts == (1,) * len(counts)
        if n >= 25:
            assert len(set(counts)) > 1
    print("Fixture structure and grouped counts passed for all seeds and sizes.")
