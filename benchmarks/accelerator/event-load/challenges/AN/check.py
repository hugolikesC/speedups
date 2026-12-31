"""Verify each answer by inspecting the active intervals between all endpoints."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def recount(horizon, events):
    cuts = {0, horizon}
    for start, stop, _ in events:
        cuts.add(start)
        cuts.add(stop)
    boundaries = sorted(cuts)
    totals = Counter()
    for left, right in zip(boundaries, boundaries[1:]):
        # An interval contributes exactly when it covers this entire span.
        net = sum(w for a, b, w in events if a <= left and right <= b)
        totals[net] += right - left
    return tuple(sorted(totals.items()))


def literal(horizon, events):
    return tuple(sorted(Counter(
        sum(w for a, b, w in events if a <= t < b) for t in range(horizon)
    ).items()))


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels = set()
    large = cancelled = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, h, events, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(h) is int and 0 <= h <= 10**15
        assert type(events) is tuple and len(events) <= 200000
        for event in events:
            assert type(event) is tuple and len(event) == 3
            assert all(type(x) is int for x in event)
            a, b, w = event
            assert 0 <= a <= b <= h and abs(w) <= 10**6
        assert type(expected) is tuple
        for pair in expected:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(x) is int for x in pair) and pair[1] > 0
        levels = [w for w, _ in expected]
        assert levels == sorted(set(levels))
        assert sum(d for _, d in expected) == h
        assert sum(w*d for w, d in expected) == sum((b-a)*w for a, b, w in events)
        assert expected == recount(h, events), label
        if h <= 100:
            assert expected == literal(h, events), label
        if h == 10**15:
            large += 1
        if expected == ((0, h),):
            cancelled += 1
    assert large >= 2 and cancelled == 4
    assert max(len(events) for _, _, events, _ in batch) >= 80
    print("Eight verified schedules including four fully cancelled positive horizons.")


if __name__ == "__main__":
    main()
