"""Independently verify the trillion-offset cases by sweeping net changes."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def sweep(horizon, events):
    changes = {0: 0, horizon: 0}
    for a, b, load in events:
        changes[a] = changes.get(a, 0) + load
        changes[b] = changes.get(b, 0) - load
    totals = {}
    previous = level = 0
    for at in sorted(changes):
        if at > previous:
            totals[level] = totals.get(level, 0) + at - previous
        level += changes[at]
        previous = at
    assert level == 0 and previous == horizon
    return tuple(sorted(totals.items()))


def verify(case):
    assert type(case) is tuple and len(case) == 4
    label, horizon, events, answer = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200_000
    for row in events:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        a, b, w = row
        assert 0 <= a <= b <= horizon and -10**6 <= w <= 10**6
    assert type(answer) is tuple
    prior = None
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        load, length = row
        assert type(load) is int and type(length) is int and length > 0
        assert prior is None or load > prior
        prior = load
    assert sum(d for _, d in answer) == horizon
    assert sum(v*d for v, d in answer) == sum((b-a)*w for a, b, w in events)
    assert sweep(horizon, events) == answer, label
    mirror = ((horizon-b, horizon-a, -w) for a, b, w in events)
    assert sweep(horizon, mirror) == tuple((-v, d) for v, d in reversed(answer))


def hand(case, spans):
    # Hand-derived constant intervals partition the timeline. Verify their
    # exact values at both ends and every event boundary inside each span.
    _, horizon, events, answer = case
    durations = {}
    left = 0
    points = {x for a, b, _ in events for x in (a, b)}
    for right, expected in spans:
        assert left < right
        for instant in points | {left, right-1}:
            if left <= instant < right:
                assert sum(w for a, b, w in events if a <= instant < b) == expected
        durations[expected] = durations.get(expected, 0) + right - left
        left = right
    assert left == horizon and tuple(sorted(durations.items())) == answer


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    for case in batch:
        verify(case)
    indexed = {case[0]: case for case in batch}
    assert len(indexed) == 8
    assert sum(h == 10**15 for _, h, _, _ in batch) >= 2
    assert any(len(events) >= 80 for _, _, events, _ in batch)
    t = 10**12
    # The shared tick carries 4 - 7. The adjacent experiment leaves it idle.
    hand(indexed["seam"], ((t, 4), (t+1, -3), (2*t, -7)))
    hand(indexed["gap"], ((t, 4), (t+1, 0), (2*t+1, -7)))
    # At 2t the six is renewed and the extra debit makes 6 - 2 - 8.
    # At 3t the debit changes to six, exactly balancing the active credit.
    hand(indexed["knots"], ((t, 0), (2*t, 4), (3*t, -4), (5*t, 0)))


if __name__ == "__main__":
    main()
