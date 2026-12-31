"""Validate the rental ledger and compare the daily totals independently."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def ledger(seed, n, horizon):
    batch = generate(seed, n, horizon)
    assert type(batch) is tuple and len(batch) == 2
    length, events = batch
    assert type(length) is int and length == horizon
    assert type(events) is tuple and len(events) == n
    assert batch == generate(seed, n, horizon)
    for i, row in enumerate(events):
        assert type(row) is tuple and len(row) == 3
        start, stop, panels = row
        assert type(start) is type(stop) is type(panels) is int
        assert 0 <= start <= stop <= horizon
        assert 0 < abs(panels) <= 1_000_000
        assert start < stop or horizon == 0
        if panels < 0:
            assert i > 0
            delivery, end, booked = events[i - 1]
            assert delivery < start and (start - delivery) % 7 == 0
            assert stop == end and -panels <= booked // 2
        elif start % 7 == 5:
            # Saturday additions are covered by the preceding booking.
            assert i > 0
            delivery, end, booked = events[i - 1]
            assert booked > 0 and delivery < start < stop <= end
            assert stop == min(start + 2, horizon)
        else:
            assert start % 7 < 5
    return events


def by_day(horizon, events):
    loads = [
        sum(panels for a, b, panels in events if a <= day < b)
        for day in range(horizon)
    ]
    return tuple((load, loads.count(load)) for load in sorted(set(loads)))


def verify(horizon, events, expected):
    answer = direct(horizon, events)
    assert type(answer) is tuple
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert sum(days for _, days in answer) == horizon
    assert sum(load * days for load, days in answer) == sum(
        (b - a) * panels for a, b, panels in events
    )
    assert answer == expected, (horizon, events, answer, expected)


def main():
    # Daily panel counts are 0, 20, 20, 26, 26, 12, 12, 12, 0.
    verify(
        9,
        ((1, 8, 20), (3, 5, 6), (5, 8, -8)),
        ((0, 2), (12, 3), (20, 2), (26, 2)),
    )
    # The control also supports arbitrary signed adjustments.
    verify(
        6,
        ((4, 6, 6), (2, 4, 5), (0, 6, -5), (3, 3, 7)),
        ((-5, 2), (0, 2), (1, 2)),
    )
    count = 0
    for seed in (-71, 0, 1, 15, 336, 2**83 + 47):
        for n in (0, 1, 2, 5, 13, 23):
            for horizon in (0, 1, 3, 5, 6, 7, 8, 14, 29, 53):
                events = ledger(seed, n, horizon)
                expected = by_day(horizon, events)
                assert all(load >= 0 for load, _ in expected)
                verify(horizon, events, expected)
                count += 1

    # Exercise the full time domain without allocating a daily array.
    far = ledger(653, 257, 10**15)
    assert far != ledger(654, 257, 10**15)
    assert any(a > 2**32 for a, _, _ in far)
    assert any(panels < 0 for _, _, panels in far)
    assert any(a % 7 == 5 for a, _, _ in far)
    print("Passed", count, "tiny ledgers, hand calculations and large generation")


if __name__ == "__main__":
    main()
