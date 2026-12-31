"""Check the booking log and reconstruct each short calendar independently."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    clock, events = data
    assert type(clock) is int and clock == horizon
    assert type(events) is tuple and len(events) == n
    balance = {}
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(x) is int for x in event)
        a, b, weight = event
        assert 0 <= a <= b <= horizon and 1 <= abs(weight) <= 4
        key = a, b
        balance[key] = balance.get(key, 0) + weight
        assert balance[key] >= 0
    assert generate(seed, n, horizon) == data
    return data


def by_tick(horizon, events):
    assert 0 <= horizon <= 660
    counts = {}
    for t in range(horizon):
        current = sum(w for a, b, w in events if a <= t < b)
        counts[current] = counts.get(current, 0) + 1
    return tuple(sorted(counts.items()))


def verify(horizon, events):
    got = direct(horizon, events)
    assert type(got) is tuple
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert got == by_tick(horizon, events)
    assert sum(d for _, d in got) == horizon
    assert sum(w * d for w, d in got) == sum((b - a) * w for a, b, w in events)
    return got


def hand_examples():
    # One of three positions is released. Two remain booked on [1,4)
    # and [6,9). Four are booked on [4,6) and [9,12).
    rows = ((9, 12, 4), (1, 6, 3), (4, 9, 2), (1, 6, -1), (12, 12, 4))
    assert verify(15, rows) == ((0, 4), (2, 6), (4, 5))
    assert verify(3, ((0, 2, -2), (1, 3, 1))) == ((-2, 1), (-1, 1), (1, 1))
    assert verify(0, ((0, 0, 4),)) == ()
    assert verify(9, ()) == ((0, 9),)


def tiny_calendars():
    sizes = (0, 1, 2, 3, 4, 6, 8, 9, 13, 15, 17, 22, 31, 48, 79, 80, 81, 119, 161)
    horizons = (0, 1, 2, 3, 6, 9, 13, 18, 24, 39, 61, 87, 124)
    trials = 0
    for seed in (-100, -1, 0, 1, 2, 3, 4, 5, 17, 34, 213, 911, 9876, 2**50 + 31):
        for n in sizes:
            horizon = horizons[trials % len(horizons)]
            data = checked(seed, n, horizon)
            result = verify(*data)
            assert all(load >= 0 for load, _ in result)
            trials += 1
    assert trials >= 180
    assert checked(6, 55, 660) != checked(7, 55, 660)
    # A full day at minute resolution must leave the afternoon break free.
    day = checked(19, 80, 660)
    histogram = dict(verify(*day))
    assert 180 <= histogram[0] < 660
    assert verify(660, day[1][::-1]) == tuple(sorted(histogram.items()))


def generation_only():
    n = 2048
    minutes = 660 * ((n + 79) // 80)
    horizon = 10**15
    _, plain = checked(72, n, minutes)
    _, scaled = checked(72, n, horizon)
    for (a, b, w), (x, y, v) in zip(plain, scaled):
        day = (a // 660) * 660
        assert day <= a < b <= day + 180 or day + 360 <= a < b <= day + 660
        assert b - a in (7, 8, 9, 10, 12, 14)
        assert w == v
        assert abs(x * minutes - a * horizon) < minutes
        assert abs(y * minutes - b * horizon) < minutes
    assert any(w < 0 for _, _, w in plain)
    assert any(a % 660 < 180 for a, _, _ in plain)
    assert any(a % 660 >= 360 for a, _, _ in plain)
    assert any(p[0] > q[0] for p, q in zip(plain, plain[1:]))
    assert any(p[2] == 4 and q[2] > 0 and p[1] == q[0] for p, q in zip(plain, plain[1:]))
    checked(5, 0, horizon)
    checked(932, 81, horizon - 1)


if __name__ == "__main__":
    hand_examples()
    tiny_calendars()
    generation_only()
