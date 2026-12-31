"""Independently evaluate constant segments and verify exact load integrals."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def independent(horizon, events):
    # Count equal rows once. For every gap, inspect all distinct intervals
    # from scratch using containment of the entire gap.
    copies = Counter(events)
    boundaries = {0, horizon}
    for a, b, _ in copies:
        boundaries.update((a, b))
    ordered = sorted(boundaries)
    times = Counter()
    for left, right in zip(ordered, ordered[1:]):
        level = sum(w * k for (a, b, w), k in copies.items()
                    if a <= left and right <= b)
        times[level] += right - left
    return tuple(sorted(times.items()))


def hand_checks(named):
    # Ridge has a doubled load at tick 3. The near-cancellation leaves
    # 1000001 for ticks 4 through 6 and just 1 at tick 7.
    ridge = (0, 1000000, 1000000, 2000000, 1000001, 1000001,
             1000001, 1, 1000000, 0, 0, 0)
    # Trough has two withdrawals and one contribution at tick 4.
    # At tick 7 a full replacement contribution restores zero.
    trough = (-1000000, -1000000, -250000, -250000, -1250000,
              -250000, -250000, 0, 0)
    for label, manual in (("ridge", ridge), ("trough", trough)):
        horizon, events, answer = named[label]
        assert horizon == len(manual)
        observed = tuple(sum(w for a, b, w in events if a <= t < b)
                         for t in range(horizon))
        assert manual == observed
        assert answer == tuple(sorted(Counter(manual).items()))


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    named = {}
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        name, h, events, expected = case
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert name not in named
        named[name] = (h, events, expected)
        assert type(h) is int and 0 <= h <= 10**15
        assert type(events) is tuple and len(events) <= 200000
        for row in events:
            assert type(row) is tuple and len(row) == 3
            a, b, w = row
            assert type(a) is type(b) is type(w) is int
            assert 0 <= a <= b <= h and abs(w) <= 1000000
        assert type(expected) is tuple
        previous = None
        for pair in expected:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is type(duration) is int and duration > 0
            assert previous is None or previous < level
            previous = level
        assert sum(d for _, d in expected) == h, name
        assert sum(v*d for v, d in expected) == sum((b-a)*w for a, b, w in events), name
        assert expected == independent(h, events), name
    assert sum(h == 10**15 for _, h, _, _ in suite) >= 2
    assert max(len(events) for _, _, events, _ in suite) == 200000
    assert min(level for _, _, _, rows in suite for level, _ in rows) < -(1 << 32)
    assert max(level for _, _, _, rows in suite for level, _ in rows) > 1 << 32
    hand_checks(named)


if __name__ == "__main__":
    check()
