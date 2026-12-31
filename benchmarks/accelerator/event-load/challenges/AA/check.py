"""Recompute active sets independently on every interval between boundaries."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def recompute(horizon, events):
    ends = {0, horizon}
    for a, b, _ in events:
        ends.add(a)
        ends.add(b)
    edges = sorted(ends)
    totals = {}
    for first, stop in zip(edges, edges[1:]):
        # No boundary falls inside this gap. Rebuild its complete active
        # set from the original intervals, without carrying a running load.
        level = sum(w for a, b, w in events if a <= first < b)
        totals[level] = totals.get(level, 0) + stop - first
    return tuple(sorted(totals.items()))


def by_hand(index):
    # The old load of 7 - 2 ends at tick 4. Its replacement is -4 + 1,
    # and the zero-width event there contributes nothing.
    handoff = (7, 5, 5, 5, -3, -3, -3, -3, 1, 0)
    # Both 12 - 7 and 11 - 3 - 3 give 5. The crossing adjustment of
    # -5 removes that load for the two central ticks.
    balance = (0, 0, 5, 5, 0, 0, 5, 5, 0)
    for name, ticks in (("handoff", handoff), ("balance", balance)):
        horizon, events, answer = index[name]
        assert horizon == len(ticks)
        for tick, level in enumerate(ticks):
            assert sum(w for a, b, w in events if a <= tick < b) == level
        assert answer == tuple((x, ticks.count(x)) for x in sorted(set(ticks)))


def main():
    tests = cases()
    assert type(tests) is tuple and len(tests) == 8
    assert tests == cases()
    index = {}
    for test in tests:
        assert type(test) is tuple and len(test) == 4
        label, horizon, events, answer = test
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 12 and label not in index
        index[label] = horizon, events, answer
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200_000
        for event in events:
            assert type(event) is tuple and len(event) == 3
            a, b, weight = event
            assert type(a) is type(b) is type(weight) is int
            assert 0 <= a <= b <= horizon and -1_000_000 <= weight <= 1_000_000

        assert type(answer) is tuple
        previous = None
        for entry in answer:
            assert type(entry) is tuple and len(entry) == 2
            load, duration = entry
            assert type(load) is type(duration) is int and duration > 0
            assert previous is None or previous < load
            previous = load
        assert sum(d for _, d in answer) == horizon, label
        integral = sum((b - a) * w for a, b, w in events)
        assert sum(load * d for load, d in answer) == integral, label
        assert recompute(horizon, events) == answer, label

    assert sum(h == 10**15 for _, h, _, _ in tests) >= 2
    assert max(len(events) for _, _, events, _ in tests) >= 80
    by_hand(index)
    print("All eight cases passed interval, integral and shape checks")


if __name__ == "__main__":
    main()
