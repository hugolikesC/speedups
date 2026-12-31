"""Recompute every expected duration from the contributing intervals."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def recount(horizon, events):
    # A tick in each elementary span suffices. Recompute its load from
    # the original intervals, without carrying changes across boundaries.
    cuts = {0, horizon}
    for start, stop, _ in events:
        cuts.add(start)
        cuts.add(stop)
    boundaries = sorted(cuts)
    totals = Counter()
    for left, right in zip(boundaries, boundaries[1:]):
        tick = right - 1
        level = sum(w for a, b, w in events if a <= tick < b)
        totals[level] += right - left
    return tuple(sorted(totals.items()))


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    answers = {}
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        label, horizon, events, answer = case
        assert type(label) is str and 0 < len(label) <= 16
        assert label.isascii() and label.isalpha() and label.islower()
        assert label not in answers
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200_000
        for event in events:
            assert type(event) is tuple and len(event) == 3
            assert all(type(x) is int for x in event)
            a, b, w = event
            assert 0 <= a <= b <= horizon and abs(w) <= 1_000_000
        assert any(
            w == v != 0 and a < b <= c < d
            for a, b, w in events for c, d, v in events
        )
        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is int and type(duration) is int and duration > 0
            assert previous is None or previous < level
            previous = level
        assert sum(dt for _, dt in answer) == horizon
        assert sum(level * dt for level, dt in answer) == sum(
            (b - a) * w for a, b, w in events
        )
        assert recount(horizon, events) == answer, label

        if horizon <= 1280:
            ticks = [0] * horizon
            for a, b, w in events:
                for tick in range(a, b):
                    ticks[tick] += w
            assert tuple(sorted(Counter(ticks).items())) == answer, label
        answers[label] = answer

    assert sum(h == 10**15 for _, h, _, _ in suite) >= 2
    assert max(len(events) for _, _, events, _ in suite) >= 80

    # Three disjoint visits of lengths four, three and two leave seven idle ticks.
    occupied = 4 + 3 + 2
    assert answers["islands"] == ((0, 16 - occupied), (6, occupied))
    # The two 7-load intervals last eleven ticks. Five drop to 3, then a
    # separate three-tick visit at 3 brings that level's total to eight.
    assert answers["residue"] == ((0, 21 - 11 - 3), (3, 2 + 3 + 3), (7, 11 - 5))


if __name__ == "__main__":
    check()
