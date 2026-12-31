"""Recompute every constant interval using direct membership tests."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def recompute(horizon, events):
    # Inside adjacent endpoints, membership of each interval is constant.
    # Use the final tick of each interval without carrying a running load.
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    ordered = sorted(boundaries)
    totals = {}
    for left, right in zip(ordered, ordered[1:]):
        tick = right-1
        load = sum(w for a, b, w in events if a <= tick < b)
        totals[load] = totals.get(load, 0) + (right-left)
    return tuple(sorted(totals.items()))


def hand_examples(batch):
    # Handoff has two high ticks before the correction, then one nearly
    # cancelled tick and one where the two negative loads overlap.
    # Notch is idle on both outside ticks and on four interior ticks.
    traces = {
        "handoff": (1000000, 1000000, 1, -1999999, -1000000, -1000000, -1000000),
        "notch": (0, -1000000, 0, 0, 999999, 0, 0, -1000000, 0),
    }
    for name, h, events, answer in batch:
        if name in traces:
            loads = [0] * h
            for a, b, w in events:
                for tick in range(a, b):
                    loads[tick] += w
            trace = traces.pop(name)
            assert tuple(loads) == trace
            assert tuple(sorted(Counter(trace).items())) == answer
    assert not traces


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    assert batch == cases()
    labels = set()
    huge = 0
    most = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        name, h, events, answer = case
        assert type(name) is str and name.isascii() and name.isalpha()
        assert name.islower() and len(name) <= 12 and name not in labels
        labels.add(name)
        assert type(h) is int and 0 <= h <= 10**15
        huge += h == 10**15
        assert type(events) is tuple and len(events) <= 200000
        most = max(most, len(events))
        for event in events:
            assert type(event) is tuple and len(event) == 3
            assert all(type(v) is int for v in event)
            a, b, w = event
            assert 0 <= a <= b <= h and -1000000 <= w <= 1000000
        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is type(duration) is int and duration > 0
            assert previous is None or previous < level
            previous = level
        assert sum(t for _, t in answer) == h
        assert sum(v*t for v, t in answer) == sum((b-a)*w for a, b, w in events)
        assert answer == recompute(h, events), name
    assert huge >= 2 and most >= 80
    hand_examples(batch)
    print("Eight cases and both hand traces passed")


if __name__ == "__main__":
    main()
