"""Independently price every region between consecutive distinct boundaries."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def by_regions(horizon, events):
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    points = sorted(boundaries)
    durations = {}
    for left, right in zip(points, points[1:]):
        # Recompute from scratch. Each event either covers this entire
        # positive-width region or is absent from it.
        net = sum(w for a, b, w in events if a <= left and right <= b)
        durations[net] = durations.get(net, 0) + right - left
    return tuple(sorted(durations.items()))


def check_record(record):
    assert type(record) is tuple and len(record) == 4
    label, horizon, events, answer = record
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200000
    for event in events:
        assert type(event) is tuple and len(event) == 3
        a, b, w = event
        assert all(type(value) is int for value in event)
        assert 0 <= a <= b <= horizon and -1000000 <= w <= 1000000
    assert type(answer) is tuple
    previous = None
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is int and type(duration) is int and duration > 0
        assert previous is None or previous < level
        previous = level
    assert sum(d for _, d in answer) == horizon, label
    assert sum(x*d for x, d in answer) == sum((b-a)*w for a, b, w in events), label
    assert answer == by_regions(horizon, events), label


def check_by_hand(records):
    # The two adjacent -8 intervals erase five ticks of the +8 background.
    # The remaining reductions of 11 and 3 leave -3 and +5 respectively.
    pockets = (0, 8, 8, 0, 0, 0, 0, 0, -3, -3, 5, 5, 8, 0)
    # The +2 is cancelled across the switch. There is no tick at zero.
    handoff = (-6, -6, -6, -6, 6, 6, 6, 6)
    # Two persistent -1 copies are offset first by one copy and then by two.
    copies = (-1, -1, -1, 0, 0, 0, 0, -2, -2, -3, -3)
    for name, trace in (("pockets", pockets), ("handoff", handoff), ("copies", copies)):
        _, horizon, events, answer = records[name]
        assert horizon == len(trace)
        actual = tuple(sum(w for a, b, w in events if a <= t < b) for t in range(horizon))
        assert actual == trace, name
        assert answer == tuple((x, trace.count(x)) for x in sorted(set(trace))), name


if __name__ == "__main__":
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    for item in batch:
        check_record(item)
    records = {item[0]: item for item in batch}
    assert len(records) == 8
    assert sum(h == 10**15 for _, h, _, _ in batch) >= 2
    assert max(len(events) for _, _, events, _ in batch) >= 80
    check_by_hand(records)
    print("Eight histograms and three hand-worked traces passed")
