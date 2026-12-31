"""Check structure and cardinalities using option counts per key."""

import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(payload, n):
    assert type(payload) is tuple and len(payload) == 3
    tables, edges, group = payload
    assert type(tables) is tuple and len(tables) == 6
    assert type(group) is int and group == 3
    assert type(edges) is tuple
    assert edges == ((0, 1, 3), (0, 1, 1), (0, 2, 2), (0, 2, 2), (3, 1, 1))
    for edge in edges:
        assert type(edge) is tuple and all(type(v) is int for v in edge)
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in row)
            assert -2 <= row[0] <= 2


def count_options(rows, column, maximum):
    counts = Counter(row[column] for row in rows)
    assert 1 <= min(counts.values()) <= max(counts.values()) <= maximum
    return counts


def combinations(tables):
    bids, menus, crews, shifts, kits, windows = tables
    menu_count = count_options(menus, 3, 4)
    crew_count = count_options(crews, 1, 2)
    shift_count = count_options(shifts, 2, 6)
    kit_count = count_options(kits, 2, 3)
    window_count = count_options(windows, 1, 3)
    assert menu_count.keys() == crew_count.keys()
    assert shift_count.keys() == kit_count.keys()
    assert window_count.keys() == {slot for _, slot, _, _ in shifts}
    assert len({(stall, slot) for _, slot, stall, _ in shifts}) == len(shifts)
    assert len({(slot, lead) for _, slot, _, lead in windows}) == len(windows)

    appointments = Counter()
    for _, slot, stall, day in shifts:
        assert slot // 6 == stall // 8
        assert day == 1 + (slot % 6) // 2
        appointments[stall] += window_count[slot]

    live = Counter()
    totals = Counter()
    for delta, vendor, stall, zone in bids:
        assert stall // 8 == zone
        ticket = abs(delta), vendor, stall
        if delta > 0:
            live[ticket] += 1
        elif delta < 0:
            assert live[ticket] > 0
            live[ticket] -= 1
        choices = (menu_count[vendor] * crew_count[vendor]
                   * appointments[stall] * kit_count[stall])
        assert 1 <= choices <= 432
        totals[zone] += choices
    return sum(totals.values())


def main():
    initial = random.getstate()
    for n in (0, 8193):
        try:
            generate(1, n)
        except ValueError:
            pass
        else:
            raise AssertionError("Out-of-range size accepted")
    for n in (*range(1, 26), 47, 48, 49, 1024, 8192):
        counts = []
        for seed in (0, 1, 47, 821):
            payload = generate(seed, n)
            shape(payload, n)
            assert generate(seed, n) == payload
            count = combinations(payload[0])
            assert n <= count <= 432 * n < 4_000_000
            if n == 1024:
                assert 1000 <= count <= 500_000
            if n == 1:
                assert count == 1
            counts.append(count)
        if n in (1, 25, 1024, 8192):
            print("n", n, "combination counts", *counts)
    assert random.getstate() == initial


if __name__ == "__main__":
    main()
