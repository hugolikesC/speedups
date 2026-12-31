"""Validate the generated relations and count choices from their key frequencies."""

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
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 2), (1, 1, 2), (2, 3, 1), (0, 1, 3))

    habitats, tanks, movements, rounds, days = tables
    water = {h: kind for _, h, kind, _ in habitats}
    location = {tank: h for _, tank, h, _ in tanks}
    assert len(water) == len(habitats) and len(location) == len(tanks)
    assert set(location.values()) == set(water)
    assert all(row[0] == 1 for table in (habitats, tanks, days) for row in table)
    assert all(0 <= day < 7 for _, day, _, _ in days)
    assert all(staff in (1, 2) and 0 <= slot < 3 for staff, _, slot, _ in rounds)
    assert len({(day, h) for _, day, _, h in days}) == len(days)
    assert len({(s, slot) for _, s, slot, _ in rounds}) == len(rounds)

    day_count = Counter(h for _, _, _, h in days)
    round_count = Counter(s for _, s, _, _ in rounds)
    assert set(day_count) == set(water)
    assert all(1 <= count <= 7 for count in day_count.values())
    assert all(1 <= count <= 3 for count in round_count.values())
    suitable = {(s, kind) for _, s, _, kind in rounds}
    assert len(suitable) == len(round_count)

    assert len(movements) == n
    stock = Counter()
    entries = Counter()
    for change, _, tank, species in movements:
        h = location[tank]
        assert (species, water[h]) in suitable
        stock[tank, species] += change
        assert stock[tank, species] >= 0
        entries[h, species] += 1

    # Each entry has one tank and habitat. Its day and round choices are independent.
    count = sum(
        amount * day_count[h] * round_count[s]
        for (h, s), amount in entries.items()
    )
    assert n <= count <= 21 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= count <= 500_000


if __name__ == "__main__":
    for seed in (2, 17, 541):
        for n in (1, 2, 7, 25, 33, 1024, 8192):
            check_case(seed, n)
    for n in (0, 8193, True):
        try:
            generate(2, n)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("All generator and grouped count checks passed")
