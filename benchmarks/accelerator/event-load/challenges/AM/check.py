"""Recompute the gap cases without carrying loads between intervals."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def from_scratch(horizon, events):
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    cuts = sorted(boundaries)
    durations = {}
    unit_gaps = 0
    was_idle = False
    for left, right in zip(cuts, cuts[1:]):
        # No endpoint lies inside this span, so test whole-span coverage.
        level = sum(w for a, b, w in events if a <= left and right <= b)
        durations[level] = durations.get(level, 0) + right - left
        if level == 0:
            # Two adjacent zero spans would be one longer idle period.
            assert right == left + 1 and not was_idle
            unit_gaps += 1
        was_idle = level == 0
    return tuple(sorted(durations.items())), unit_gaps


def verify(horizon, events, answer):
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    area = 0
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(value) is int for value in event)
        a, b, weight = event
        assert 0 <= a <= b <= horizon and -1000000 <= weight <= 1000000
        area += (b - a) * weight
    assert type(answer) is tuple
    previous = None
    elapsed = integral = 0
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is type(duration) is int
        assert duration > 0 and (previous is None or previous < level)
        previous = level
        elapsed += duration
        integral += level * duration
    assert elapsed == horizon and integral == area
    independent, gaps = from_scratch(horizon, events)
    assert answer == independent, (answer, independent)
    return gaps


def main():
    # Hand-derived loads in chronological order, before grouping by level.
    worked = {
        "onegap": (5, 0, 5),
        "busybridge": (5, 5, 5, -4, 5, 5, 5, 5),
        "relaygap": (8, 8, 8, 8, 8, 8, 0, -4, -4, -4, -4, -4, -4, -4),
        "nestedzero": (7, 4, 4, 4, 2, 2, 0, 2, 2, 4, 4, 4, 7),
        "edgegaps": (0, -8, -8, -3, -3, -3, 0, -3, -3, -3, -3, -3, 6, 6, 0),
    }
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, horizon, events, answer = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 16 and label not in labels
        labels.add(label)
        gaps = verify(horizon, events, answer)
        if label in worked:
            ticks = worked[label]
            assert len(ticks) == horizon
            literal = tuple(
                sum(w for a, b, w in events if a <= t < b)
                for t in range(len(ticks))
            )
            assert literal == ticks
            assert tuple(sorted(Counter(ticks).items())) == answer
        if label == "busybridge":
            assert gaps == 0 and all(level != 0 for level, _ in answer)
        else:
            assert gaps == dict(answer)[0]
    assert worked.keys() <= labels
    assert sum(h == 10**15 for _, h, _, _ in batch) >= 2
    assert max(len(events) for _, _, events, _ in batch) >= 80
    print("Verified all eight histograms and five hand-derived timelines")


if __name__ == "__main__":
    main()
