"""Recompute complete histograms using coverage of elementary intervals."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def coverage(horizon, events):
    # An interval containing any tick between consecutive cuts contains all
    # of them. Recompute each sum from scratch without tracking active jobs.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.add(a)
        cuts.add(b)
    cuts = sorted(cuts)
    totals = {}
    for left, right in zip(cuts, cuts[1:]):
        level = sum(w for a, b, w in events if a <= left and b >= right)
        totals[level] = totals.get(level, 0) + right - left
    return tuple(sorted(totals.items()))


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8 and cases() == data
    manual = {
        "handoff": (11, 2, -2, 3, 5, 9, 11),
        "gaps": (7, 0, 6, 11, 0, 0, -2, 3, 7),
    }
    seen = set()
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, h, events, answer = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in seen
        seen.add(label)
        assert type(h) is int and 0 <= h <= 10**15
        assert type(events) is tuple and len(events) <= 200000
        for event in events:
            assert type(event) is tuple and len(event) == 3
            assert all(type(x) is int for x in event)
            a, b, w = event
            assert 0 <= a <= b <= h and -1000000 <= w <= 1000000
        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is int and type(duration) is int and duration > 0
            assert previous is None or previous < level
            previous = level
        assert sum(d for _, d in answer) == h, label
        assert sum(v*d for v, d in answer) == sum((b-a)*w for a, b, w in events), label
        assert answer == coverage(h, events), label
        if label in manual:
            trace = manual[label]
            assert h == len(trace)
            assert tuple(sum(w for a, b, w in events if a <= t < b)
                         for t in range(len(trace))) == trace
            assert answer == tuple((v, trace.count(v)) for v in sorted(set(trace)))

    assert seen.issuperset(manual)
    assert sum(h == 10**15 for _, h, _, _ in data) >= 2
    assert max(len(events) for _, _, events, _ in data) >= 80
    assert any(len(answer) == h == 2*len(events) and h > 2000
               for _, h, events, answer in data)
    print("Verified all eight histograms, both manual traces and every signed integral.")


if __name__ == "__main__":
    check()
