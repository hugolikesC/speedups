"""Check the expected histograms without enumerating long timelines."""

from collections import Counter
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def recompute(horizon, events):
    # No event starts or stops inside an elementary span. Test coverage
    # from scratch on each span, without carrying forward a running sum.
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.add(a)
        boundaries.add(b)
    ordered = sorted(boundaries)
    durations = {}
    for left, right in zip(ordered, ordered[1:]):
        net = sum(w for a, b, w in events if a <= left and right <= b)
        durations[net] = durations.get(net, 0) + right - left
    return tuple(sorted(durations.items()))


def check_case(case):
    assert type(case) is tuple and len(case) == 4
    label, h, events, answer = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(h) is int and 0 <= h <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(x) is int for x in event)
        a, b, w = event
        assert 0 <= a <= b <= h and -1000000 <= w <= 1000000
    assert events == tuple(sorted(events, reverse=True)), label

    assert type(answer) is tuple
    previous = None
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is int and type(duration) is int and duration > 0
        assert previous is None or previous < level, label
        previous = level
    assert sum(d for _, d in answer) == h, label
    assert sum(v * d for v, d in answer) == sum((b - a) * w for a, b, w in events), label
    assert answer == recompute(h, events), label


def check_hand_examples(index):
    # At 2 the four nonempty loads add to 7 + 5 - 8 - 6 = -2.
    # Removing -6 at 5 gives 4. Removing the pair 5 and -8 at 9 leaves 7.
    tied_ticks = (0, 0, -2, -2, -2, 4, 4, 4, 4, 7, 7, 7)
    # The second arrival takes 6 to 10. Both copies of -5 enter at 5.
    # At 8 the load returns to 6. The final -4 reduces that to 2.
    suffix_ticks = (6, 6, 10, 10, 10, 0, 0, 0, 6, 6, 6, 2, 2)
    for label, ticks in (("ties", tied_ticks), ("suffix", suffix_ticks)):
        _, h, events, answer = index[label]
        assert h == len(ticks)
        assert ticks == tuple(sum(w for a, b, w in events if a <= t < b) for t in range(h))
        assert answer == tuple(sorted(Counter(ticks).items()))


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    assert batch == cases()
    for case in batch:
        check_case(case)
    index = {item[0]: item for item in batch}
    assert len(index) == 8
    assert sum(h == 10**15 for _, h, _, _ in batch) >= 2
    assert max(len(events) for _, _, events, _ in batch) >= 80
    check_hand_examples(index)

    _, h, events, answer = index["descending"]
    reflected = tuple((h - b, h - a, w) for a, b, w in reversed(events))
    assert index["ascending"] == ("ascending", h, reflected, answer)
    assert index["handoff"][3] == ((-2, 20),)
    assert index["staircase"][3][0][0] < -(1 << 31)
    print("OK for eight reversed batches and two hand-worked histories")


if __name__ == "__main__":
    main()
