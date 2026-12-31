"""Schema, occupancy and reporting grid checks for laundry bookings."""

import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import _station, direct, generate


def generated(seed, n, horizon):
    args = generate(seed, n, horizon)
    assert args == generate(seed, n, horizon)
    assert type(args) is tuple and len(args) == 2
    size, events = args
    assert type(size) is int and size == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(v) is int for v in event)
        start, stop, watts = event
        assert 0 <= start <= stop <= horizon
        assert watts in (450, 950, 1700, 1800, 2400)
    return events


def check_station():
    rng = Random(733)
    saw_overlap = saw_wait = False
    for day in range(7):
        for _ in range(32):
            opening = day * 288 + 84
            closing = day * 288 + 264
            washer = dryer = opening
            can_dry = False
            for a, b, watts in _station(day, rng):
                assert opening <= a < b <= closing
                if watts in (450, 950, 1700):
                    assert a >= washer and b - a in (7, 9, 12)
                    saw_overlap |= a < dryer
                    washer = b
                    can_dry = True
                else:
                    assert can_dry and b - a in (6, 8, 10, 12)
                    assert max(washer, dryer) <= a <= max(washer + 2, dryer)
                    saw_wait |= a > washer + 2
                    dryer = b
                    can_dry = False
    assert saw_overlap and saw_wait


def check_short(seed, n, horizon):
    events = generated(seed, n, horizon)
    week = generate(seed, n, 2016)[1]
    assert tuple(w for _, _, w in events) == tuple(w for _, _, w in week)
    expected = {}
    for tick in range(horizon):
        load = sum(w for a, b, w in events if a <= tick < b)
        # Compare against midpoint membership on the original five-minute grid.
        center = (2 * tick + 1) * 2016
        assert load == sum(w for a, b, w in week if 2 * horizon * a <= center < 2 * horizon * b)
        expected[load] = expected.get(load, 0) + 1
    got = direct(horizon, events)
    assert type(got) is tuple
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert sum(duration for _, duration in got) == horizon
    assert got == tuple(sorted(expected.items()))


def check_large_grid():
    horizon = 10**15
    assert generated(17, 0, horizon) == ()
    events = generated(17, 900, horizon)
    assert generated(17, 12, horizon) == events[:12]
    assert events != generate(18, 900, horizon)[1]
    raw = generated(17, 900, 2016)
    for (a, b, w), (x, y, v) in zip(raw, events):
        assert v == w and x < y
        for slot, tick in ((a, x), (b, y)):
            assert (2 * tick - 1) * 2016 < 2 * slot * horizon <= (2 * tick + 1) * 2016


if __name__ == "__main__":
    bookings = ((0, 3, 450), (3, 6, 1800), (3, 5, 950), (6, 6, 2400))
    assert direct(8, bookings) == ((0, 2), (450, 3), (1800, 1), (2750, 2))
    assert direct(4, ((0, 4, -2), (1, 4, 2))) == ((-2, 1), (0, 3))
    check_station()
    check_short(31, 17, 0)
    check_short(31, 0, 16)
    check_short(31, 90, 7)
    rng = Random(937)
    for seed in range(240):
        check_short(seed, rng.randrange(42), rng.randrange(91))
    check_large_grid()
    print("Laundry booking checks passed.")
