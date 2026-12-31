"""Verify the analytic schedules without scanning long timelines."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def recompute(horizon, events):
    # A span between consecutive distinct boundaries is either fully
    # contained in each event or disjoint from its interior.
    points = {0, horizon}
    for a, b, _ in events:
        points.update((a, b))
    times = sorted(points)
    totals = {}
    for left, right in zip(times, times[1:]):
        level = sum(w for a, b, w in events if a <= left and right <= b)
        totals[level] = totals.get(level, 0) + right - left
    return tuple(sorted(totals.items()))


def check_record(record):
    assert type(record) is tuple and len(record) == 4
    label, horizon, events, answer = record
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    for event in events:
        assert type(event) is tuple and len(event) == 3
        a, b, w = event
        assert type(a) is type(b) is type(w) is int
        assert 0 <= a <= b <= horizon and -1000000 <= w <= 1000000

    assert type(answer) is tuple
    prev = None
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is type(duration) is int and duration > 0
        assert prev is None or prev < level
        prev = level
    assert sum(dt for _, dt in answer) == horizon, label
    assert sum(v * dt for v, dt in answer) == sum((b - a) * w for a, b, w in events), label
    assert answer == recompute(horizon, events), label


def check_hand_examples(schedules):
    # Stagger cancels from 17 to 23. Include the idle ticks at 0 and 30.
    stagger = (
        (0,) + (11,) * 2 + (-6,) * 5 + (-1,) + (16,) * 8
        + (0,) * 6 + (-11,) + (-4,) + (7,) * 5 + (0,)
    )
    # Turn changes from -3 to 8 at 13. The handoff at 14 preserves 8.
    turn = (-9,) * 7 + (-5,) * 2 + (-3,) * 4 + (8,) * 15 + (6,) * 9
    for name, trace in (("stagger", stagger), ("turn", turn)):
        horizon, events, answer = schedules[name]
        assert horizon == len(trace)
        for t, expected in enumerate(trace):
            assert sum(w for a, b, w in events if a <= t < b) == expected
        assert answer == tuple((v, trace.count(v)) for v in sorted(set(trace)))


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    assert records == cases()
    schedules = {}
    for record in records:
        check_record(record)
        label, horizon, events, answer = record
        assert label not in schedules
        schedules[label] = horizon, events, answer
    assert sum(h == 10**15 for _, h, _, _ in records) >= 2
    assert max(len(events) for _, _, events, _ in records) >= 80
    check_hand_examples(schedules)


if __name__ == "__main__":
    main()
