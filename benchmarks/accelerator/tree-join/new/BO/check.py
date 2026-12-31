"""Validate timetable structure and count connections by grouped arithmetic."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def count_plans(tables, n):
    runs, calls, departures, outward, inward = tables
    assert len(calls) == n and outward == inward
    lengths = Counter()
    types = {}
    for doors, layout, position, kind in inward:
        assert kind in (1, 2, 3) and doors in (0, 1, 2)
        types.setdefault(layout, kind)
        assert types[layout] == kind
        lengths[layout] += 1
        assert position == lengths[layout]
    assert all(min(n, 2) <= size <= 8 for size in lengths.values())

    services = {}
    for w, run, kind, layout in runs:
        assert w == 1 and run not in services and types[layout] == kind
        services[run] = (kind, lengths[layout])

    demand = Counter()
    visits = Counter()
    previous = {}
    for w, pulse, minute, run in calls:
        hour = pulse % 24
        assert w == 1 and 3 <= 60 * hour - minute <= 10
        assert run in services and 6 <= hour <= 22
        if run in previous:
            assert hour == previous[run] + 1
        else:
            assert hour <= 20
        previous[run] = hour
        demand[pulse] += 1
        visits[run] += 1
    assert set(services) == set(visits) and max(visits.values()) <= 3

    supply = Counter()
    onward_cars = Counter()
    for w, minute, layout, pulse in departures:
        assert w == 1 and layout in lengths
        assert 4 <= minute - 60 * (pulse % 24) <= 14
        supply[pulse] += 1
        onward_cars[pulse] += lengths[layout]
    assert set(supply) == {p for p in demand if p % 24 != 22}
    assert all(1 <= k <= min(4, demand[p]) for p, k in supply.items())

    # Each inbound car can connect to each outward car in the same pulse.
    by_kind = Counter()
    for _, pulse, _, run in calls:
        kind, inbound_cars = services[run]
        by_kind[kind] += inbound_cars * onward_cars[pulse]
    return sum(by_kind.values())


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
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < i and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 3), (1, 1, 3), (2, 2, 1), (0, 3, 1))
    assert result == generate(seed, n)
    count = count_plans(tables, n)
    assert (n - n // 3) * min(n, 2) ** 2 <= count <= 256 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


if __name__ == "__main__":
    for n in (1, 2, 7, 8, 15, 16, 25, 1024, 8192):
        totals = tuple(check(seed, n) for seed in (3, 14, 67, 231))
        if n >= 25:
            assert len(set(totals)) > 1
    print("All checks passed.")
