"""Verify expected results by testing membership on constant spans."""

from collections import Counter
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def load_at(events, t):
    return sum(w for a, b, w in events if a <= t < b)


def reference(horizon, events):
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.add(a)
        boundaries.add(b)
    cuts = sorted(boundaries)
    durations = Counter()
    for left, right in zip(cuts, cuts[1:]):
        # No event starts or stops strictly inside this span.
        durations[load_at(events, left)] += right - left
    return tuple(sorted(durations.items()))


def main():
    # At tick 10, weights 5 and 3 leave as 7 and 1 enter. Both
    # sides still include the -2 adjustment, giving two ticks at 6.
    # In the second trace the background of -9 never reaches zero.
    hand = {
        "handoff": (0,) * 7 + (5, 3, 6, 6, 7),
        "belowzero": (-9,) * 10 + (-4, -8, -4, -1),
    }
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        name, horizon, events, answer = case
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert name not in labels
        labels.add(name)
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200000
        for event in events:
            assert type(event) is tuple and len(event) == 3
            a, b, w = event
            assert type(a) is type(b) is type(w) is int
            assert 0 <= a <= b <= horizon and -1000000 <= w <= 1000000
        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is type(duration) is int and duration > 0
            assert previous is None or previous < level
            previous = level
        assert sum(d for _, d in answer) == horizon, name
        integral = sum((b - a) * w for a, b, w in events)
        assert sum(level * d for level, d in answer) == integral, name
        assert reference(horizon, events) == answer, name
        if name in hand:
            trace = hand[name]
            assert len(trace) == horizon
            assert all(load_at(events, t) == v for t, v in enumerate(trace))
            assert tuple(sorted(Counter(trace).items())) == answer
    assert labels.issuperset(hand)
    assert sum(h == 10**15 for _, h, _, _ in batch) >= 2
    assert any(len(events) >= 80 for _, _, events, _ in batch)
    print("Eight histograms and both hand traces verified.")


if __name__ == "__main__":
    main()
