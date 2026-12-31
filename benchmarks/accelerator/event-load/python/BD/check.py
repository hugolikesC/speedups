"""Small direct checks and exact large-horizon examples."""

from collections import Counter
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from candidate import _ordered, solve


def direct(horizon, events):
    counts = Counter(
        sum(w for a, b, w in events if a <= tick < b)
        for tick in range(horizon)
    )
    return tuple(sorted(counts.items()))


def check(horizon, events, expected=None):
    if expected is None:
        expected = direct(horizon, events)
    for method in (solve, _ordered):
        result = method(horizon, events)
        assert type(result) is tuple
        assert all(type(pair) is tuple and len(pair) == 2
                   and type(pair[0]) is int and type(pair[1]) is int
                   and pair[1] > 0 for pair in result)
        assert sum(duration for _, duration in result) == horizon
        assert result == expected, (method.__name__, horizon, events[:12], result, expected)


def tiny():
    check(0, ())
    check(0, ((0, 0, -5), (0, 0, 17)))
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(12, ((0, 6, 1), (6, 12, 1), (6, 6, 2)))
    check(37, ((0, 8, 9), (8, 37, 9), (0, 37, -9)))
    check(42, ((12, 20, 1), (21, 30, 2), (0, 42, -1)))
    check(17, ((0, 17, 2), (1, 4, -9), (6, 13, 5)))
    for width in (11, 12, 13):
        check(60, ((0, 13, 4), (13, 13 + width, -3), (13 + width, 60, -5)))
    rng = Random(471)
    for i in range(720):
        h = rng.randrange(0, 49)
        events = []
        for j in range(rng.randrange(0, 20)):
            a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
            w = rng.choice((-1000000, -7, -2, -1, 0, 1, 2, 7, 1000000))
            events.append((a, b, w))
            if j % 7 == 3:
                events.append((a, b, -w if i % 2 else w))
        rng.shuffle(events)
        events = tuple(events)
        expected = direct(h, events)
        check(h, events, expected)
        if i % 9 == 0:
            scale = 100000000003
            check(h * scale, tuple((a * scale, b * scale, w) for a, b, w in events),
                  tuple((v, d * scale) for v, d in expected))
        if h and i % 4 == 0:
            # Stretch only the first and last tick. This preserves all
            # interior spacings while moving them far from both ends.
            left, right = 10**12 + i, 10**14 - i
            times = [0] + [left + t for t in range(1, h)] + [left + h + right]
            stretched = tuple((times[a], times[b], w) for a, b, w in events)
            counts = Counter(dict(expected))
            counts[sum(w for a, b, w in events if a == 0 < b)] += left
            counts[sum(w for a, b, w in events if a < h == b)] += right
            check(times[-1], stretched, tuple(sorted(counts.items())))


def large():
    h = 10**15
    mid = h // 2
    q = h // 4
    check(h, (), ((0, h),))
    check(h, ((0, h, -1000000),), ((-1000000, h),))
    check(h, ((h - 1, h, 1),), ((0, h - 1), (1, 1)))
    check(h, ((0, h, -4), (1, 1, 2), (0, h, 6)), ((2, h),))
    check(h, ((0, mid, 7), (mid, h, -11), (mid - 1, mid + 2, 3),
              (0, h, -2), (1, 1, -17), (3, h - 3, 0)),
          ((-13, mid - 2), (-10, 2), (5, mid - 1), (8, 1)))
    check(h, ((3, h - 3, -4), (3, h - 3, 4)), ((0, h),))
    check(h, ((0, mid, -4), (mid, h, -4)), ((-4, h),))
    check(h, ((1, h - 1, 6), (q, 3 * q, -8), (mid - 5, mid + 5, 2)),
          ((-2, mid - 10), (0, 12), (6, mid - 2)))
    p = 2**31 - 1
    check(h, ((p, 3 * p, 4), (2 * p, 4 * p, -5)),
          ((-5, p), (-1, p), (0, h - 3 * p), (4, p)))
    check(h, ((0, h, -1000000),) * 10001, ((-10001000000, h),))

    # Partition a long timeline into disjoint blocks of unequal lengths.
    events = []
    totals = Counter()
    start = 0
    for i in range(12000):
        width = 1000003 + (i * 19) % 97
        level = (i * 31) % 107 - 53
        events.append((start, start + width, level))
        totals[level] += width
        start += width
    Random(190).shuffle(events)
    check(start, tuple(events), tuple(sorted(totals.items())))


if __name__ == "__main__":
    tiny()
    large()
    print("All direct, scaled, stretched and analytic checks passed.")
