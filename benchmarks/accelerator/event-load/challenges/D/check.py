"""Recompute every load independently between consecutive event boundaries."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def recompute(horizon, events):
    points = {0, horizon}
    for start, end, _ in events:
        points.update((start, end))
    points = sorted(points)
    times = {}
    for left, right in zip(points, points[1:]):
        # No event changes within this span. Start from zero for each span.
        level = sum(w for a, b, w in events if a <= left and right <= b)
        times[level] = times.get(level, 0) + right - left
    return tuple(sorted(times.items()))


def check():
    # By hand, a standing charge of 5 falls to -2, then -6 while two
    # rebates overlap. A change at tick 8 turns a charge of 1 into -1.
    # In the second example three touching rebates act as one from 1 to
    # 11. The offset of 4 cancels them from 2 to 10 except for the extra 3.
    hand = {
        "streak": (5, -2, -2, -2, -6, -6, 1, 1, -1, -1, -1, 5),
        "handoff": (0, -4, 0, 0, 0, 0, -3, -3, -3, 0, -4, 0, 0),
    }
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels = set()
    big = 0
    most = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, horizon, events, answer = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200_000
        big += horizon == 10**15
        most = max(most, len(events))
        for event in events:
            assert type(event) is tuple and len(event) == 3
            assert all(type(x) is int for x in event)
            a, b, w = event
            assert 0 <= a <= b <= horizon and -1_000_000 <= w <= 1_000_000

        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is int and type(duration) is int and duration > 0
            assert previous is None or level > previous
            previous = level
        assert sum(d for _, d in answer) == horizon, label
        assert sum(k * d for k, d in answer) == sum((b - a) * w for a, b, w in events), label
        assert recompute(horizon, events) == answer, label

        if horizon <= 280:
            ticks = tuple(sum(w for a, b, w in events if a <= t < b) for t in range(horizon))
            assert tuple(sorted(Counter(ticks).items())) == answer, label
            if label in hand:
                assert hand.pop(label) == ticks, label
    assert not hand and big >= 2 and most >= 80


if __name__ == "__main__":
    check()
    print("All eight rebate cases passed.")
