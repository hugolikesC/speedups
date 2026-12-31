"""Independent checks by interval membership, with no endpoint updates."""

from collections import Counter
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def histogram(horizon, events):
    # Membership is constant between consecutive endpoints. Sum the
    # original signed weights afresh inside each such piece.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    points = sorted(cuts)
    counts = Counter()
    for left, right in zip(points, points[1:]):
        net = sum(w for a, b, w in events if a <= left and right <= b)
        counts[net] += right - left
    return tuple(sorted(counts.items()))


def check_hand(rows):
    # Withdrawal starts at tick two. The credit changes from three to
    # two at tick seven, leaving one tick at minus five before release.
    # Neutral spends four ticks at minus three and two at plus six.
    worked = {
        "withdrawal": (0, 0, -7, -7, -4, -4, -4, -5, 2, 2, 0),
        "neutral": (-3, -3, -3, -3, 6, 6, 0, 0),
    }
    for label, ticks in worked.items():
        horizon, events, answer = rows[label]
        assert horizon == len(ticks)
        for t, expected in enumerate(ticks):
            assert sum(w for a, b, w in events if a <= t < b) == expected
        assert tuple(sorted(Counter(ticks).items())) == answer
    assert sum(worked["neutral"]) == 0


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8 and data == cases()
    rows = {}
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, h, events, answer = case
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isalpha() and label not in rows and len(label) <= 24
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
            value, duration = pair
            assert type(value) is type(duration) is int and duration > 0
            assert previous is None or previous < value
            previous = value
        assert sum(d for _, d in answer) == h
        assert sum(x * d for x, d in answer) == sum((b - a) * w for a, b, w in events)
        assert histogram(h, events) == answer, label

        # Each schedule must expose a globally inverted sign. Reversing
        # the input order alone must preserve both signs and durations.
        flipped = tuple((a, b, -w) for a, b, w in events)
        inverted = tuple((-x, d) for x, d in reversed(answer))
        assert inverted != answer and histogram(h, flipped) == inverted, label
        assert histogram(h, events[::-1]) == answer, label
        rows[label] = h, events, answer

    assert sum(h == 10**15 for h, _, _ in rows.values()) >= 2
    assert max(len(events) for _, events, _ in rows.values()) >= 80
    check_hand(rows)
    print("All eight analytic histograms, sign reversals and hand checks passed")


if __name__ == "__main__":
    check()
