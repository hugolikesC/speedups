"""Verify the analytical cases from the load on each elementary interval."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def recompute(horizon, events):
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    points = sorted(boundaries)
    durations = {}
    for left, right in zip(points, points[1:]):
        net = sum(w for a, b, w in events if a <= left < b)
        durations[net] = durations.get(net, 0) + right - left
    return tuple(sorted(durations.items()))


def verify(case):
    assert type(case) is tuple and len(case) == 4
    name, horizon, events, answer = case
    assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
    assert type(horizon) is int and 0 <= horizon <= 10**15
    assert type(events) is tuple and len(events) <= 200_000
    for row in events:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        a, b, w = row
        assert 0 <= a <= b <= horizon and abs(w) <= 10**6
    assert type(answer) is tuple
    last = None
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        level, count = row
        assert type(level) is int and type(count) is int and count > 0
        assert last is None or last < level
        last = level
    assert sum(d for _, d in answer) == horizon
    assert sum(w*d for w, d in answer) == sum((b-a)*w for a, b, w in events)
    assert recompute(horizon, events) == answer, name


def hand(case, expected):
    # Only the explicit small suffix is sampled. Earlier ticks are idle.
    _, horizon, events, _ = case
    start = horizon - len(expected)
    assert min(a for a, _, _ in events) == start
    loads = tuple(sum(w for a, b, w in events if a <= t < b)
                  for t in range(start, horizon))
    assert loads == expected


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    for case in batch:
        verify(case)
    indexed = {case[0]: case for case in batch}
    assert len(indexed) == 8
    assert sum(h == 10**15 for _, h, _, _ in batch) >= 2
    assert max(len(events) for _, _, events, _ in batch) >= 80

    # At offset three the five departs and the two-unit debit begins.
    # At offset six the positive two cancels that debit for one tick.
    hand(indexed["swap"], (5, 2, 2, -5, -5, -2, 0, 2))
    # From offsets two through twelve the nines cancel. The two smaller
    # debits survive in separate windows and the final two ticks net six.
    hand(indexed["cancel"], (9, 9, 0, 0, -2, -2, -2, -2, 0, 0, -3, -3, -3, 6, 6))
    hand(indexed["last"], (-1_000_000,))


if __name__ == "__main__":
    main()
