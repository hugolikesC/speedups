"""Small tick controls and analytic checks for large sparse event streams."""

import os
import sys
from collections import Counter
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def direct(horizon, events):
    ticks = Counter(sum(w for a, b, w in events if a <= t < b) for t in range(horizon))
    return tuple(sorted(ticks.items()))


def check(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple and actual == expected, (horizon, len(events), actual[:8], expected[:8])
    previous = None
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        value, duration = pair
        assert type(value) is type(duration) is int and duration > 0
        assert previous is None or previous < value
        previous = value
    assert sum(d for _, d in actual) == horizon
    assert sum(v*d for v, d in actual) == sum((b-a)*w for a, b, w in events)


def tiny():
    rng = Random(32987)
    for _ in range(600):
        h = rng.randrange(38)
        records = []
        for _ in range(rng.randrange(42)):
            if records and rng.randrange(5) == 0:
                a, b, w = rng.choice(records)
                w *= rng.choice((-1, 1))
            else:
                a, b = sorted((rng.randrange(h+1), rng.randrange(h+1)))
                w = rng.choice((-10**6, -9, -2, -1, 0, 1, 3, 10**6))
            records.append((a, b, w))
        events = tuple(records)
        expected = direct(h, events)
        check(h, events, expected)
        # Stretch the same trace and reverse the input, exercising sparse
        # timestamps without iterating through the stretched horizon.
        unit = 2147483647
        stretched = tuple((a*unit, b*unit, w) for a, b, w in reversed(events))
        check(h*unit, stretched, tuple((w, d*unit) for w, d in expected))


def known():
    h = 10**15
    u = h // 10
    check(0, ((0, 0, 3),), ())
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(h, (), ((0, h),))
    check(h, ((0, h, -1000000),), ((-1000000, h),))
    check(h, ((h-1, h, 6),), ((0, h-1), (6, 1)))
    check(h, ((0, h, 7), (0, h, -7), (h, h, 2)), ((0, h),))
    check(h, ((u, 9*u, -1000000), (3*u, 7*u, 200000), (0, h, 800000)),
          ((-200000, 4*u), (0, 4*u), (800000, 2*u)))
    check(h, ((u, h, -2), (0, u, -2), (u, u, 11), (u, h, 1)),
          ((-2, u), (-1, 9*u)))
    check(h, ((0, u, 2), (u, 3*u, 2), (u, 3*u, 2), (u, 3*u, -2)),
          ((0, 7*u), (2, 3*u)))


def nested():
    # Every growing prefix of positive loads lasts two units, one on
    # either side of the midpoint or both together for the innermost one.
    n = 12001
    for unit in (1, 2147483647):
        events, expected = [], []
        level = 0
        for i in range(n):
            weight = 10**6 - i % 127
            level += weight
            events.append((i*unit, (2*n-i)*unit, weight))
            expected.append((level, 2*unit))
        Random(57).shuffle(events)
        check(2*n*unit, tuple(events), tuple(expected))


def repeated():
    # Spill an endpoint table mid-group. The first two records of each
    # group cancel, even when they land in separate blocks.
    unit = 10**9
    events = []
    expected = Counter()
    for i in range(3600):
        a, b = i*unit, (i+1)*unit
        weight = i % 13 - 6
        events.extend(((a, b, -51), (a, b, 51), (a, b, 3), (a, b, weight-3)))
        expected[weight] += unit
    check(3600*unit, tuple(events), tuple(sorted(expected.items())))
    # A heavily repeated prefix is followed by isolated, unique events.
    events = [(0, unit, -1)] * 200
    events.extend((2*i*unit, (2*i+1)*unit, 5) for i in range(1, 5001))
    check(10002*unit, tuple(events), ((-200, unit), (0, 5001*unit), (5, 5000*unit)))
    # A distinct prefix triggers raw sorting before the repeating suffix.
    prefix = tuple((2*i*unit, (2*i+1)*unit, -4) for i in range(64))
    suffix = ((0, 128*unit, 3),) * 4097
    check(128*unit, prefix + suffix, ((12287, 64*unit), (12291, 64*unit)))


if __name__ == "__main__":
    tiny()
    known()
    nested()
    repeated()
    print("600 random traces and their stretches, 9 known cases and 5 large batches verified")
