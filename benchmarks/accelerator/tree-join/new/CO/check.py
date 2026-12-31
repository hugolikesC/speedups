"""Validate the schedule and count combinations by booking."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert result == generate(seed, n)
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 6
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2
    assert type(group) is int and group == 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 1), (1, 2, 3), (1, 2, 1), (2, 2, 1), (3, 2, 3))

    rooms, entries, periods, gear, rates, instruments = tables
    assert len(periods) == n
    room_ids = {r[2] for r in rooms}
    slots = {r[1] for r in rates}
    kinds = {r[3] for r in instruments}
    assert len(room_ids) == len(rooms)
    assert len(slots) == len(rates)
    assert len(kinds) == len(instruments)

    booking_room = {}
    signs = {}
    for delta, room, booking, revision in entries:
        recorded_room = booking_room.setdefault(booking, room)
        assert room in room_ids and recorded_room == room
        history = signs.get(booking, ())
        assert revision == len(history)
        signs[booking] = history + (delta,)
    assert all(h in ((1,), (0,), (1, -1)) for h in signs.values())

    occupied = set()
    period_count = Counter()
    for _, day, slot, booking in periods:
        assert slot in slots
        key = (booking_room[booking], day, slot)
        assert key not in occupied
        occupied.add(key)
        period_count[booking] += 1
    gear_count = Counter()
    for units, booking, kind, line in gear:
        assert kind in kinds and units in (1, 2)
        assert line == gear_count[booking]
        gear_count[booking] += 1

    # Rooms, rates and instrument types contribute one match apiece.
    assert period_count.keys() == gear_count.keys() == signs.keys()
    assert all(len(signs[b]) <= period_count[b] <= 6 for b in signs)
    assert all(1 <= gear_count[b] <= min(4, period_count[b]) for b in signs)
    count = sum(len(signs[b]) * gear_count[b] * period_count[b] for b in signs)
    assert n <= count <= 8 * n
    if n == 1024:
        assert 1_000 <= count <= 500_000
    if n == 8192:
        assert count < 4_000_000


def main():
    for n in (1, 2, 3, 25, 1024, 8192):
        for seed in (7, 53, 419):
            check(seed, n)
    for bad in (0, -1, 8193, True, 1.5):
        try:
            generate(7, bad)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("Checks passed")


if __name__ == "__main__":
    main()
