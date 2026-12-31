"""Validate synthetic inputs using grouped counts in opposite directions."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 3
    assert data == generate(seed, n)
    tables, edges, group = data
    assert type(group) is int and group == 1
    assert type(edges) is tuple and edges == (
        (0, 2, 2), (0, 1, 1), (0, 2, 3), (3, 2, 2)
    )
    for edge in edges:
        assert type(edge) is tuple and all(type(k) is int for k in edge)
    assert type(tables) is tuple and len(tables) == 5
    for rows in tables:
        assert type(rows) is tuple and 1 <= len(rows) <= n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2

    programs, events, passes, starts, kits = tables
    day_for = {a: day for _, day, a, _ in programs}
    assert len(day_for) == len(programs)
    assert len(events) == n
    positive = {ref: (q, a, c) for q, ref, a, c in events if q > 0}
    assert len(positive) == sum(q > 0 for q, *_ in events)
    for qty, ref, activity, channel in events:
        assert qty and activity in day_for
        if qty < 0:
            assert positive.pop(ref) == (-qty, activity, channel)

    fares = Counter(day for _, day, _, _ in passes)
    menus = Counter(station for _, _, station, _ in kits)
    times = Counter(a for _, _, _, a in starts)
    assert fares.keys() == set(day_for.values())
    assert times.keys() == day_for.keys()
    assert menus.keys() == {s for _, _, s, _ in starts}
    assert max(fares.values()) <= 3 and max(times.values()) <= 6
    assert max(menus.values()) <= 5

    # Sum compatible start and kit choices for each event, including reversals.
    options = Counter()
    for _, _, station, activity in starts:
        options[activity] += menus[station]
    forward = Counter()
    for _, _, activity, _ in events:
        day = day_for[activity]
        forward[day] += fares[day] * options[activity]

    # Independently carry enquiry counts to each station and then each pass.
    inquiries = Counter(a for _, _, a, _ in events)
    station_day = {}
    visits = Counter()
    for _, _, station, a in starts:
        assert station_day.setdefault(station, day_for[a]) == day_for[a]
        visits[station] += inquiries[a]
    by_day = Counter()
    for _, _, station, _ in kits:
        by_day[station_day[station]] += visits[station]
    reverse = Counter()
    for _, day, _, _ in passes:
        reverse[day] += by_day[day]
    assert forward == reverse
    count = sum(forward.values())
    assert n <= count <= 90 * n < 4_000_000
    return count


def main():
    for bad in (0, -1, 8193, False, 1.5):
        try:
            generate(3, bad)
        except (TypeError, ValueError):
            continue
        raise AssertionError("invalid size accepted")
    for i in range(120):
        check(i, 1 + i % 40)
    for seed in (1, 2, 11, 83):
        for n in (1, 25, 1024, 8192):
            count = check(seed, n)
            if n == 1024:
                assert 1_000 <= count <= 500_000


if __name__ == "__main__":
    main()
