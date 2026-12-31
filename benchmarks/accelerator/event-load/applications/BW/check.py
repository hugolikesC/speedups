"""Verify community bookings and independently count occupied ticks."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, horizon):
    assert type(data) is tuple and len(data) == 2
    length, events = data
    assert type(length) is int and length == horizon and 0 <= length <= 10**15
    assert type(events) is tuple and len(events) == n and 0 <= n <= 200000
    for i, event in enumerate(events):
        assert type(event) is tuple and len(event) == 3
        assert all(type(value) is int for value in event)
        a, b, load = event
        assert 0 <= a <= b <= horizon and 1 <= abs(load) <= 4
        if load < 0:
            assert i > 0
            x, y, count = events[i-1]
            assert (x, y) == (a, b) and count >= -load


def by_tick(horizon, events):
    durations = {}
    for tick in range(horizon):
        occupied = sum(qty for a, b, qty in events if a <= tick < b)
        assert occupied >= 0
        durations[occupied] = durations.get(occupied, 0) + 1
    return tuple(sorted(durations.items()))


def tiny(seed, n, horizon):
    data = generate(seed, n, horizon)
    validate(data, n, horizon)
    assert data == generate(seed, n, horizon)
    actual = direct(*data)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int and row[1] > 0
    assert sum(duration for _, duration in actual) == horizon
    assert actual == by_tick(*data)


def large(seed, n):
    # Generate only. A second-resolution service day gives the underlying
    # stop times, so every other resolution must round within half a tick.
    reference = generate(seed, n, 57600)
    validate(reference, n, 57600)
    horizon = 10**15
    extended = generate(seed, n, horizon)
    validate(extended, n, horizon)
    assert extended == generate(seed, n, horizon)
    for (a, b, count), (x, y, seats) in zip(reference[1], extended[1]):
        assert count == seats
        assert abs(a*horizon - 57600*x) <= 28800
        assert abs(b*horizon - 57600*y) <= 28800
    if n >= 1000:
        events = extended[1]
        assert any(q < 0 for _, _, q in events)
        assert len({q for _, _, q in events}) >= 5
        assert len({a for a, _, _ in events}) < n
        assert any(left[0] > right[0] for left, right in zip(events, events[1:]))
        assert events != generate(seed+1, n, horizon)[1]


def main():
    # Tick loads after one cancellation are 0,2,2,4,4,3,3,3,3,2,0,0.
    records = ((1, 5, 2), (3, 8, 3), (3, 8, -1), (5, 9, 1), (8, 10, 2))
    assert direct(12, records) == ((0, 3), (2, 3), (3, 4), (4, 2))
    assert direct(5, ((0, 2, -1), (2, 5, 2), (2, 2, 11))) == ((-1, 2), (2, 3))
    assert direct(0, ((0, 0, 3),)) == ()
    assert direct(4, ()) == ((0, 4),)
    rng = Random(41831)
    for n in (0, 1, 2, 3, 5, 8, 11, 12, 17, 23, 37, 59, 82, 107):
        for horizon in (0, 1, 2, 3, 5, 8, 11, 14, 19, 25, 37, 49, 66, 91, 127, 180):
            tiny(rng.randrange(-2**40, 2**40), n, horizon)
    for seed, count in ((0, 0), (1, 1), (-27, 1024), (2**78+1, 4031)):
        large(seed, count)
    print("224 small cases, hand examples and four large-horizon generations passed")


if __name__ == "__main__":
    main()
