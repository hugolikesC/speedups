"""Independently recover loads by full coverage of elementary spans."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from stress import cases
finally:
    sys.path.pop(0)


def reference(horizon, events):
    cuts = sorted({0, horizon} | {t for a, b, _ in events for t in (a, b)})
    profile = []
    times = Counter()
    for left, right in zip(cuts, cuts[1:]):
        # Revisit every row, carrying no running load between spans.
        value = sum(w for a, b, w in events if a <= left and right <= b)
        profile.append((left, right, value))
        times[value] += right - left
    return tuple(sorted(times.items())), tuple(profile)


def verify(horizon, events, answer):
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200_000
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
        assert previous is None or previous < level
        previous = level
    assert sum(d for _, d in answer) == horizon
    integral = sum((b - a) * w for a, b, w in events)
    assert sum(k * d for k, d in answer) == integral
    recovered, profile = reference(horizon, events)
    assert recovered == answer, (recovered, answer)
    return profile


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    data = {}
    profiles = {}
    for row in suite:
        assert type(row) is tuple and len(row) == 4
        label, horizon, events, answer = row
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 16 and label not in data
        profiles[label] = verify(horizon, events, answer)
        data[label] = horizon, events, answer
    assert sum(h == 10**15 for h, _, _ in data.values()) >= 2
    assert max(len(e) for _, e, _ in data.values()) >= 80

    # Hand calculation one. Seven twice minus nine gives five. The
    # overlapping withdrawal takes this to minus three, then minus seven.
    assert profiles["handoff"] == (
        (0, 1, 0), (1, 3, 5), (3, 5, -3), (5, 8, -7),
        (8, 11, 5), (11, 12, 5), (12, 14, -6),
    )
    # Hand calculation two. The halves carry three and minus three.
    # The middle six ticks incur a further subtraction of two.
    assert profiles["split"] == (
        (0, 3, 3), (3, 6, 1), (6, 9, -5), (9, 12, -3),
    )

    for original, shuffled in (("handoff", "shuffled"), ("banks", "mixed")):
        h, before, expected = data[original]
        other_h, after, actual = data[shuffled]
        assert before != after and Counter(before) == Counter(after)
        assert h == other_h and expected == actual
        assert profiles[original] == profiles[shuffled]

    _, first, first_answer = data["split"]
    _, second, second_answer = data["cancel"]
    assert Counter((a, b) for a, b, _ in first) == Counter((a, b) for a, b, _ in second)
    assert Counter(w for _, _, w in first) == Counter(w for _, _, w in second)
    assert sum(k * d for k, d in first_answer) == sum(k * d for k, d in second_answer) == -12
    assert first_answer != second_answer


if __name__ == "__main__":
    check()
    print("ok")
