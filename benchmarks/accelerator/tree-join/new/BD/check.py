"""Verify the fleet and bound the join via small frequency tables."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check_counts(tables, n):
    zones, stations, units, segments, lines = tables
    region = {zone: area for _, area, _, zone in zones}
    area_of_site = {site: region[zone] for _, site, zone, _ in stations}
    assert len(region) == len(zones)
    assert len(area_of_site) == len(stations)
    assert len(units) == len({unit for _, unit, _, _ in units}) == n

    # Each card belongs to one tariff plan and has one to three components.
    card_plan = {}
    components = Counter()
    for _, card, _, plan in lines:
        assigned = card_plan.setdefault(card, plan)
        assert assigned == plan
        components[card] += 1
    assert all(1 <= number <= 3 for number in components.values())

    # Check contiguous coverage and count component rows per whole plan.
    end = Counter()
    choices = Counter()
    for duration, plan, start, card in segments:
        assert card_plan[card] == plan
        assert start == end[plan] and duration in (1, 2)
        end[plan] += 4 * duration
        assert not any(start < boundary < end[plan] for boundary in (8, 20))
        choices[plan] += components[card]
    assert all(hour == 4 * min(6, n) for hour in end.values())
    assert all(1 <= count <= 18 for count in choices.values())

    # Offline stations still contribute rows. No tariff combinations are expanded.
    fleet = Counter()
    contracts = {}
    for _, _, site, plan in units:
        assigned = contracts.setdefault(site, plan)
        assert plan in choices and assigned == plan
        fleet[area_of_site[site], plan] += 1
    assert len(contracts) == len(stations)
    total = sum(size * choices[plan] for (_, plan), size in fleet.items())
    assert n <= total <= 18 * n < 4_000_000
    if n == 1:
        assert total == 1
    if n == 1024:
        assert 1_000 <= total <= 500_000


def validate(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and len(tables) == 5
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(k) is int and -(2**31) <= k < 2**31 for k in row)
            assert -2 <= row[0] <= 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(i) is int for i in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 3, 2), (1, 1, 2), (2, 3, 1), (3, 3, 1))
    assert type(group) is int and group == 1
    check_counts(tables, n)


if __name__ == "__main__":
    for size in (1, 25, 1024, 8192):
        for seed in (13, 82, 537, 4283):
            validate(seed, size)
    for seed in range(120):
        validate(seed, seed + 1)
    for size in (0, 8193, True):
        try:
            generate(13, size)
        except ValueError:
            continue
        raise AssertionError(size)
    print("Checks passed")
