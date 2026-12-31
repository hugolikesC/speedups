"""Verify the eight histograms without walking a long timeline."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def by_spans(horizon, events):
    # Independently ask which events cover each entire elementary span.
    edges = {0, horizon}
    for a, b, _ in events:
        edges.update((a, b))
    cuts = sorted(edges)
    counts = Counter()
    for lo, hi in zip(cuts, cuts[1:]):
        load = sum(w for a, b, w in events if a <= lo and hi <= b)
        counts[load] += hi - lo
    return tuple(sorted(counts.items()))


def by_tick(horizon, events):
    assert horizon <= 100
    ticks = [0] * horizon
    for a, b, w in events:
        for t in range(a, b):
            ticks[t] += w
    return tuple(ticks)


def verify(horizon, events, answer):
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(x) is int for x in event)
        a, b, w = event
        assert 0 <= a <= b <= horizon and abs(w) <= 1000000
    assert type(answer) is tuple
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair) and pair[1] > 0
    assert all(p[0] < q[0] for p, q in zip(answer, answer[1:]))
    assert sum(duration for _, duration in answer) == horizon
    integral = sum((b - a) * w for a, b, w in events)
    assert sum(load * duration for load, duration in answer) == integral
    assert by_spans(horizon, events) == answer
    stripped = tuple(e for e in reversed(events) if e[0] < e[1] and e[2])
    assert by_spans(horizon, stripped) == answer
    # Reflect time and negate loads. Mirroring [a,b) maps tick t to H-1-t.
    mirror = tuple((horizon - b, horizon - a, -w) for a, b, w in events)
    assert by_spans(horizon, mirror) == tuple((-v, d) for v, d in reversed(answer))
    if horizon <= 100:
        assert tuple(sorted(Counter(by_tick(horizon, events)).items())) == answer


def hand_examples():
    # The negative job overlaps two ticks of the positive one.
    first = ((0, 3, 4), (1, 5, -6), (1, 1, 13), (5, 5, -81))
    assert by_tick(5, first) == (4, -2, -2, -6, -6)
    verify(5, first, ((-6, 2), (-2, 2), (4, 1)))

    # Touching jobs exactly match the offset. Only tick six stays busy.
    second = ((1, 3, 9), (3, 5, 9), (1, 5, -9), (3, 3, 30), (6, 7, 4))
    assert by_tick(8, second) == (0, 0, 0, 0, 0, 0, 4, 0)
    verify(8, second, ((0, 7), (4, 1)))


def check_cases():
    data = cases()
    assert type(data) is tuple and len(data) == 8 and cases() == data
    labels = set()
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label, horizon, events, answer = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 16 and label not in labels
        labels.add(label)
        verify(horizon, events, answer)
    assert sum(h == 10**15 for _, h, _, _ in data) >= 2
    assert max(len(events) for _, _, events, _ in data) >= 80
    assert any(h == 0 and events for _, h, events, _ in data)
    assert any(
        h > 0 and events and all(a == b for a, b, _ in events)
        for _, h, events, _ in data
    )


if __name__ == "__main__":
    hand_examples()
    check_cases()
