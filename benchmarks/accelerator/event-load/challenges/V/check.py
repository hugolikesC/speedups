"""Verify each analytic histogram independently on compressed coordinates."""

import os
import sys
from bisect import bisect_left
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def recompute(horizon, events):
    edges = {0, horizon}
    for left, right, _ in events:
        edges.add(left)
        edges.add(right)
    times = sorted(edges)
    changes = [0] * len(times)
    for left, right, weight in events:
        changes[bisect_left(times, left)] += weight
        changes[bisect_left(times, right)] -= weight
    result = Counter()
    active = 0
    for i in range(len(times)-1):
        active += changes[i]
        result[active] += times[i+1] - times[i]
    assert active + changes[-1] == 0
    return tuple(sorted(result.items()))


def verify(horizon, events, expected):
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(v) is int for v in event)
        left, right, weight = event
        assert 0 <= left <= right <= horizon and abs(weight) <= 10**6
    assert type(expected) is tuple
    previous = None
    for entry in expected:
        assert type(entry) is tuple and len(entry) == 2
        level, duration = entry
        assert type(level) is type(duration) is int and duration > 0
        assert previous is None or level > previous
        previous = level
    assert sum(length for _, length in expected) == horizon
    assert sum(level*length for level, length in expected) == sum(
        (b-a)*w for a, b, w in events
    )
    assert recompute(horizon, events) == expected


def main():
    items = cases()
    assert type(items) is tuple and len(items) == 8 and items == cases()
    labels = set()
    for item in items:
        assert type(item) is tuple and len(item) == 4
        label, horizon, events, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        verify(horizon, events, expected)
    assert sum(h == 10**15 for _, h, _, _ in items) >= 2
    assert max(len(events) for _, _, events, _ in items) >= 80

    # Hand calculations in tick order. Concentric layers restore zero
    # around the two middle ticks. The handoff changes -2 to 9 at ten.
    manual = {
        "rings": (0, 4, 4, -3, -3, 0, -2, -2, 0, -3, -3, 4, 4, 0),
        "handoff": (-2, -2, 3, 3, -4, -4, -2, -2, -2, -2,
                    9, 9, 9, 9, 7, 7, 3, 3, -2, -2),
    }
    assert manual.keys() <= labels
    for label, horizon, events, expected in items:
        if label in manual:
            ticks = manual[label]
            assert len(ticks) == horizon
            assert ticks == tuple(sum(w for a, b, w in events if a <= t < b)
                                  for t in range(horizon))
            assert tuple(sorted(Counter(ticks).items())) == expected
    print("Eight exact histograms and both hand calculations verified")


if __name__ == "__main__":
    main()
