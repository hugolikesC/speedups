"""Recompute each constant interval independently from event membership."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def recompute(horizon, events):
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.add(a)
        cuts.add(b)
    cuts = sorted(cuts)
    counts = Counter()
    for left, right in zip(cuts, cuts[1:]):
        level = sum(w for a, b, w in events if a <= left < b)
        counts[level] += right - left
    return tuple(sorted(counts.items()))


def hand_checks(answers):
    # Unmask. The sevens cancel until tick 10. Only the 3 remains on
    # [2,6), then the delayed negative seven stands alone on [10,13).
    assert answers["unmask"] == ((-7, 13 - 10), (0, 2 + 4 + 3), (3, 6 - 2))
    # Relay. At 8 the incoming -6 and -3 replace -9 exactly. At 12,
    # replacing -6 by +6 adds 12. At 15 both +5 and +6 end.
    assert answers["relay"] == ((-4, 8 + 4), (-3, 18 - 15), (0, 20 - 18), (8, 15 - 12))


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8 and entries == cases()
    answers = {}
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, horizon, events, answer = entry
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in answers
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200_000
        for event in events:
            assert type(event) is tuple and len(event) == 3
            assert all(type(x) is int for x in event)
            a, b, w = event
            assert 0 <= a <= b <= horizon and abs(w) <= 10**6
        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, ticks = pair
            assert type(level) is int and type(ticks) is int and ticks > 0
            assert previous is None or previous < level
            previous = level
        assert sum(d for _, d in answer) == horizon, label
        assert sum(k * d for k, d in answer) == sum((b - a) * w for a, b, w in events), label
        assert recompute(horizon, events) == answer, label
        if horizon <= 256:
            counts = Counter(sum(w for a, b, w in events if a <= t < b)
                             for t in range(horizon))
            assert tuple(sorted(counts.items())) == answer, label
        answers[label] = answer
    assert sum(h == 10**15 for _, h, _, _ in entries) >= 2
    assert max(len(e) for _, _, e, _ in entries) >= 80
    hand_checks(answers)
    print("Checked all eight event histories.")


if __name__ == "__main__":
    main()
