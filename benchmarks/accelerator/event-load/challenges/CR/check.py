"""Reconstruct each level from active reservations on elementary spans."""

from os.path import dirname
import sys

sys.path.insert(0, dirname(__file__))
from stress import cases


def sample(events, tick):
    return sum(w for a, b, w in events if a <= tick < b)


def reference(horizon, events):
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    points = sorted(boundaries)
    totals = {}
    for left, right in zip(points, points[1:]):
        load = sample(events, left)
        assert sample(events, right - 1) == load
        totals[load] = totals.get(load, 0) + right - left
    return tuple(sorted(totals.items()))


def verify(record):
    assert type(record) is tuple and len(record) == 4
    label, horizon, events, answer = record
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(field) is int for field in event)
        a, b, load = event
        assert 0 <= a <= b <= horizon and abs(load) <= 1000000
    assert type(answer) is tuple
    previous = None
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is type(duration) is int and duration > 0
        assert previous is None or level > previous
        previous = level
    assert sum(width for _, width in answer) == horizon
    assert sum(level * width for level, width in answer) == sum(
        (b - a) * w for a, b, w in events
    )
    assert reference(horizon, events) == answer, label


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and cases() == records
    for record in records:
        verify(record)
    named = {label: (h, events, result) for label, h, events, result in records}
    assert len(named) == 8
    assert sum(h == 10**15 for h, _, _ in named.values()) >= 2
    assert max(len(events) for _, events, _ in named.values()) >= 80

    # At tick seven the outgoing 3 and 1 are replaced by a single 3.
    # In the second trace the 4 and 2 together cancel the standing -6.
    by_hand = (
        ("relay", (0, 2, 2, 5, 5, 6, 6, 5, 5, 1, 0, 0)),
        ("rebate", (-6, -6, -2, -2, 0, 3, 3, 0, -2, -2, -6, -6)),
    )
    for label, trace in by_hand:
        horizon, events, answer = named[label]
        assert horizon == len(trace) == 12
        assert tuple(sample(events, t) for t in range(12)) == trace
        assert tuple((x, trace.count(x)) for x in sorted(set(trace))) == answer
    h, events, _ = named["notches"]
    assert sample(events, h - 33) == 0
    assert tuple(sample(events, h - 32 + i) for i in range(32)) == tuple(range(1, 33))
    h, events, _ = named["rollover"]
    assert sample(events, h // 2 - 1) > 2**31 - 1
    assert sample(events, h // 2) < -(2**31)
    print("Eight profiles, two hand traces, ordered durations and all integrals verified")


if __name__ == "__main__":
    check()
