"""Verify lighting schedules and short power-duration reports."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def per_minute(horizon, events):
    assert horizon <= 120
    totals = {}
    for minute in range(horizon):
        watts = sum(w for a, b, w in events if a <= minute < b)
        totals[watts] = totals.get(watts, 0) + 1
    return tuple(sorted(totals.items()))


def verify_input(seed, n, horizon):
    args = generate(seed, n, horizon)
    assert type(args) is tuple and len(args) == 2
    assert args == generate(seed, n, horizon)
    end, events = args
    assert type(end) is int and end == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(field) is int for field in event)
        a, b, w = event
        assert 0 <= a <= b <= horizon and -1000000 <= w <= 1000000
        assert not horizon or a < b
    return events


def verify_output(horizon, events):
    actual = direct(horizon, events)
    assert type(actual) is tuple and actual == per_minute(horizon, events)
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        watts, minutes = pair
        assert type(watts) is int and type(minutes) is int and minutes > 0
    assert sum(d for w, d in actual) == horizon
    assert sum(w*d for w, d in actual) == sum(w*(b-a) for a, b, w in events)
    return actual


def check():
    # A dimmed key and two touching lamps. Idle minutes are 0 and 11.
    cues = ((1, 11, 90), (2, 10, 600), (4, 7, -150), (5, 8, 120), (8, 10, 120))
    expected = ((0, 2), (90, 2), (540, 1), (660, 2), (690, 2), (810, 3))
    assert verify_output(12, cues) == expected
    assert sum(w*d for w, d in expected) == 5850
    assert verify_output(8, ((1, 5, 3), (4, 7, -4))) == ((-4, 2), (-1, 1), (0, 2), (3, 3))
    assert verify_output(4, ((0, 4, -10), (0, 4, 10), (2, 2, 100))) == ((0, 4),)

    trials = 0
    for seed in (-997, 0, 1, 23, 101, 2**62 + 39):
        for n in (0, 1, 2, 3, 4, 12, 18, 35, 64, 117):
            for horizon in (0, 1, 2, 11, 31, 63, 92):
                events = verify_input(seed, n, horizon)
                result = verify_output(horizon, events)
                assert all(w >= 0 for w, d in result)
                trials += 1

    # Only generation at long horizons. Verify signed contributions and
    # independently varying layouts without allocating per-minute storage.
    h = 10**15
    verify_input(0, 0, h)
    verify_input(2, 1, h)
    cues = verify_input(47, 2048, h)
    assert cues != verify_input(48, 2048, h)
    assert any(w < 0 for _, _, w in cues) and any(w > 0 for _, _, w in cues)
    assert len({(a, b) for a, b, _ in cues}) < len(cues)
    assert len({w for _, _, w in cues}) > 10
    assert min(a for a, _, _ in cues) > 0 and max(b for _, b, _ in cues) < h
    print(trials, "small schedules passed along with hand and long-horizon checks")


if __name__ == "__main__":
    check()
