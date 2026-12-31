"""Check the public input contract and count combinations by controller."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_shape(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < i and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 3), (0, 3, 3), (2, 2, 1), (2, 1, 2))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    assert len(tables[1]) == n


def count_combinations(tables):
    zones, plantings, schedule, runs, dates = tables
    owner = {zone: controller for _, _, zone, controller in zones}
    assert len(owner) == len(zones)
    assert set(owner) == {row[3] for row in plantings}
    plant_count = Counter(owner[row[3]] for row in plantings)
    run_count = Counter(row[1] for row in runs)
    date_count = Counter(row[2] for row in dates)
    day_count = Counter(row[3] for row in schedule)
    assert plant_count.keys() == day_count.keys()
    assert len({(day, ctrl) for _, day, _, ctrl in schedule}) == len(schedule)
    assert max(day_count.values()) <= 5
    assert max(run_count.values()) <= 3
    assert max(date_count.values()) <= 4

    # Each weekday entry combines three independent sets of matching rows.
    total = 0
    for _, day, profile, controller in schedule:
        assert day in date_count and profile in run_count
        total += plant_count[controller] * date_count[day] * run_count[profile]
    return total


def check():
    for n in (1, 2, 3, 5, 7, 8, 25, 28, 43, 1024, 8192):
        counts = set()
        for seed in (0, 11, 37, 201):
            result = generate(seed, n)
            check_shape(result, n)
            assert generate(seed, n) == result
            total = count_combinations(result[0])
            assert n <= total <= 60 * n < 4_000_000
            if n >= 28:
                assert total >= 4 * n
            if n == 1024:
                assert 1_000 <= total <= 500_000
            counts.add(total)
        if n == 1:
            assert counts == {1}
        if n >= 1024:
            assert len(counts) > 1
    for bad in (-1, 0, 8193, True, 1.5):
        try:
            generate(0, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    check()
    print("All checks passed.")
