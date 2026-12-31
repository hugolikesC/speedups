"""Validate the five input tables and count join choices by their keys."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(batch, n):
    assert type(batch) is tuple and len(batch) == 3
    tables, edges, group = batch
    assert type(tables) is tuple and len(tables) == 5
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -2147483648 <= v <= 2147483647 for v in row)
            assert -2 <= row[0] <= 2
    assert type(group) is int and group == 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 3, 1), (1, 2, 3), (1, 2, 2), (3, 1, 2))
    return tables


def grouped_count(tables):
    events, offers, options, starts, stations = tables
    active = {}
    resort_of = {}
    demand = Counter()
    for index, (change, inquiry, resort, day) in enumerate(events):
        assert resort_of.setdefault(day, resort) == resort
        if change == 1:
            assert index == inquiry
            active[inquiry] = day
        else:
            original_day = active.pop(inquiry)
            assert change == -1 and original_day == day
        demand[day] += 1

    menu_sizes = Counter(day for _, day, _, _ in offers)
    assert demand.keys() <= menu_sizes.keys() and max(menu_sizes.values()) <= 4
    offer_ids = {key for _, _, key, _ in offers}
    assert len(offer_ids) == len(offers)
    levels = Counter(key for _, _, _, key in options)
    assert levels.keys() == offer_ids and max(levels.values()) <= 3
    assert len({(key, level) for _, level, _, key in options}) == len(options)

    start_sizes = Counter(key for _, _, key, _ in starts)
    assert start_sizes.keys() == offer_ids and max(start_sizes.values()) <= 4
    slot_ids = {slot for _, slot, _, _ in starts}
    assert len(slot_ids) == len(starts)
    units = Counter(slot for _, _, slot, _ in stations)
    assert units.keys() == slot_ids and max(units.values()) <= 2
    for vacant, _, _, capacity in stations:
        assert 0 <= vacant <= capacity <= 2

    # One subtotal per offer, regardless of how many inquiries share it.
    station_rows = Counter()
    for opened, slot, key, minute in starts:
        assert opened in (0, 1) and 0 <= minute < 1440
        station_rows[key] += units[slot]
    return sum(demand[day] * levels[key] * station_rows[key]
               for _, day, key, _ in offers)


def main():
    for n in (1, 2, 7, 25, 101, 1024, 8192):
        counts = set()
        for seed in (1, 13, 70, 503):
            batch = generate(seed, n)
            assert batch == generate(seed, n)
            tables = validate(batch, n)
            assert len(tables[0]) == n
            count = grouped_count(tables)
            assert n <= count <= 96 * n < 4_000_000
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1_000 <= count <= 500_000
            counts.add(count)
        if n >= 25:
            assert len(counts) > 1

    for n in (0, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("Expected an out-of-range error")
    print("Passed deterministic input and grouped count checks for 28 batches.")


if __name__ == "__main__":
    main()
