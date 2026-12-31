"""Check the fixed answers by interval containment and by hand."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(h, events):
    # Every event either contains an entire elementary span or misses it.
    # Rebuild each span from scratch without carrying any running load.
    boundaries = {0, h}
    for a, b, _ in events:
        boundaries.update((a, b))
    cuts = sorted(boundaries)
    result = {}
    for left, right in zip(cuts, cuts[1:]):
        level = sum(w for a, b, w in events if a <= left and right <= b)
        result[level] = result.get(level, 0) + right - left
    return tuple(sorted(result.items()))


def check():
    # Independent hand calculations in time order, including idle ticks.
    hand = {
        "pinhole": (5, 5, 5, 5, 0, 5, 5, 5, 5),
        "handoff": (-6, -6, -6, -2, -2, 4, -2, -2, -6, -6, -6, -6),
        "shadow": (0, 7, 7, 0, 0, 0, -3, 0, 3, 0, 0, 7, 7, 0),
    }
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    seen = set()
    for entry in suite:
        assert type(entry) is tuple and len(entry) == 4
        label, h, events, answer = entry
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in seen
        seen.add(label)
        assert type(h) is int and 0 <= h <= 10**15
        assert type(events) is tuple and len(events) <= 200000
        for triple in events:
            assert type(triple) is tuple and len(triple) == 3
            assert all(type(x) is int for x in triple)
            a, b, w = triple
            assert 0 <= a <= b <= h and -1_000_000 <= w <= 1_000_000
        assert type(answer) is tuple
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
        assert all(x[0] < y[0] for x, y in zip(answer, answer[1:])), label
        assert sum(d for _, d in answer) == h, label
        expected_area = sum((b - a) * w for a, b, w in events)
        assert sum(level * d for level, d in answer) == expected_area, label
        assert answer == reference(h, events), label
        if label in hand:
            assert h == len(hand[label])
            actual = tuple(sum(w for a, b, w in events if a <= tick < b)
                           for tick in range(h))
            assert actual == hand[label], label
            assert tuple(sorted(Counter(hand[label]).items())) == answer, label
    assert seen.issuperset(hand)
    assert sum(h == 10**15 for _, h, _, _ in suite) >= 2
    assert any(len(events) >= 80 for _, _, events, _ in suite)
    print("All eight duration cases passed")


if __name__ == "__main__":
    check()
