"""Independent checks for the library concurrency workload."""

import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def generated(seed, n, horizon):
    pair = generate(seed, n, horizon)
    assert pair == generate(seed, n, horizon)
    assert type(pair) is tuple and len(pair) == 2
    length, events = pair
    assert type(length) is int and length == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(x) is int for x in event)
        a, b, count = event
        assert 0 <= a <= b <= horizon
        assert 1 <= count <= 3 or 12 <= count <= 28
    return events


def check_ticks(horizon, events):
    # Count books present at each observation directly from the loans.
    counts = {}
    for tick in range(horizon):
        copies = sum(c for a, b, c in events if a <= tick < b)
        counts[copies] = counts.get(copies, 0) + 1
    result = direct(horizon, events)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int for x in row) and row[1] > 0
    assert result == tuple(sorted(counts.items()))
    assert sum(d for _, d in result) == horizon


def check_small():
    loans = ((1, 4, 2), (3, 6, 1), (4, 5, 3), (5, 5, 5))
    assert direct(7, loans) == ((0, 2), (1, 1), (2, 2), (3, 1), (4, 1))
    check_ticks(0, generated(1, 20, 0))
    check_ticks(1, generated(2, 0, 1))
    check_ticks(8, ((1, 5, 3), (4, 7, -4)))
    check_ticks(9, ((0, 9, 3), (0, 9, -3), (3, 3, -5), (9, 9, 2)))
    rng = Random(192)
    for seed in range(256):
        horizon = rng.randrange(80)
        events = generated(seed, rng.randrange(40), horizon)
        check_ticks(horizon, events)
        check_ticks(horizon, tuple(reversed(events)))


def check_calendar():
    # Compare the same records in minute units and on a very fine grid.
    period = 280 * 1440
    huge = 10**15
    original = generated(618, 512, period)
    large = generated(618, 512, huge)
    assert original != generated(619, 512, period)
    assert generated(618, 9, period) == original[:9]
    assert generated(618, 0, huge) == ()
    terms = set()
    for (a, b, count), (x, y, load) in zip(original, large):
        assert count == load
        assert 0 <= a < b <= period
        start, checkout = divmod(a, 1440)
        end, returned = divmod(b, 1440)
        assert start % 7 < 5 and end % 7 < 5
        assert start // 98 == end // 98
        assert start % 98 < end % 98 <= 81
        assert 480 <= checkout < 960 and 540 <= returned <= 960
        if end % 98 == 81:
            assert returned == 960
        terms.add(start // 98)
        for minute, tick in ((a, x), (b, y)):
            # Nearest grid line with a later boundary winning a tie.
            assert -period < 2 * (tick * period - minute * huge) <= period
    assert terms == {0, 1, 2}
    assert any(c >= 12 for _, _, c in original)
    assert any(c <= 3 for _, _, c in original)


if __name__ == "__main__":
    check_small()
    check_calendar()
    print("Library loan checks passed.")
