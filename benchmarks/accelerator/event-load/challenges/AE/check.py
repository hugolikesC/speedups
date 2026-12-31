"""Reconstruct each load directly from all events covering a given point."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def active(events, tick):
    return sum(w for a, b, w in events if a <= tick < b)


def independent(horizon, events):
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    cuts = sorted(boundaries)
    times = {}
    for left, right in zip(cuts, cuts[1:]):
        load = active(events, left)
        times[load] = times.get(load, 0) + right - left
    return tuple(sorted(times.items()))


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8 and cases() == data
    by_label = {}
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, horizon, events, answer = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in by_label
        by_label[label] = events
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200000
        for row in events:
            assert type(row) is tuple and len(row) == 3
            assert all(type(v) is int for v in row)
            a, b, w = row
            assert 0 <= a <= b <= horizon and -1000000 <= w <= 1000000

        assert type(answer) is tuple
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int for v in pair) and pair[1] > 0
        assert all(p[0] < q[0] for p, q in zip(answer, answer[1:]))
        assert sum(d for _, d in answer) == horizon
        assert sum(w * d for w, d in answer) == sum((b - a) * w for a, b, w in events)
        assert independent(horizon, events) == answer, label

    assert sum(h == 10**15 for _, h, _, _ in data) >= 2
    assert max(len(events) for events in by_label.values()) >= 80

    # Six for four ticks, then ten less four for five, then twice three
    # for the last three. The handoffs create no intermediate load.
    assert [active(by_label["sixrelay"], t) for t in range(12)] == [6] * 12
    # Debt of two for three, four and three ticks. The two ticks of
    # debt one begin exactly as the middle group hands over.
    trace = [0, -2, -2, -2, 0, 0, -2, -2, -2, -2, -1, -1, 0, -2, -2, -2, 0]
    assert [active(by_label["debtgaps"], t) for t in range(17)] == trace
    # The two encodings agree even before discarding time order.
    folded = [7, -5, 9, 7, -5, -5, 7, 9, -5, 7]
    for label in ("nestpair", "flatpair"):
        assert [active(by_label[label], t) for t in range(20)] == [folded[t // 2] for t in range(20)]


if __name__ == "__main__":
    check()
