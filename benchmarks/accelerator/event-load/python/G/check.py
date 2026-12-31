"""Independent duration checks and closed-form large cases."""

from collections import Counter
from itertools import product
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from candidate import solve


def direct(horizon, events):
    counts = Counter()
    for tick in range(horizon):
        counts[sum(weight for a, b, weight in events if a <= tick < b)] += 1
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert all(result[i-1][0] < result[i][0] for i in range(1, len(result)))
    assert sum(width for _, width in result) == horizon
    assert sum(w * size for w, size in result) == sum((b - a) * w for a, b, w in events)
    assert result == expected, (horizon, events[:8], result[:8], expected[:8])


def tiny():
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(0, ((0, 0, -1),), ())
    verify(1, ((0, 1, -2), (0, 1, 1)), ((-1, 1),))
    # Stretching times fivefold forces every nonconstant window through
    # sorting. Both paths send all active loads into the same bucket.
    pool = [(a, b, w) for b in range(5) for a in range(b + 1) for w in (-5, 0, 5)]
    for events in product(pool, repeat=2):
        verify(4, events, direct(4, events))
        stretched = tuple((5 * a, 5 * b, w) for a, b, w in events)
        verify(20, stretched, direct(20, stretched))

    rng = Random(131)
    for _ in range(700):
        h = rng.randrange(36)
        rows = []
        for i in range(rng.randrange(24)):
            if i and rng.randrange(5) == 0:
                a, b, w = rng.choice(rows)
                rows.append((a, b, rng.choice((w, -w))))
            else:
                a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
                w = rng.choice((-1000000, -2, -1, 0, 1, 2, 1000000, rng.randint(-89, 89)))
                rows.append((a, b, w))
        events = tuple(rows)
        exact = direct(h, events)
        verify(h, events, exact)
        # Translate to a large coordinate, varying whether the right
        # boundary is flush or followed by another idle tick.
        outer = 10**15
        offset = outer - h - (len(rows) % 2)
        shifted = tuple((offset + a, offset + b, w) for a, b, w in events)
        translated = dict(exact)
        translated[0] = translated.get(0, 0) + outer - h
        verify(outer, shifted, tuple(sorted(translated.items())))


def long_times():
    h = 10**15
    verify(h, (), ((0, h),))
    verify(h, ((1, h - 1, -1000000),), ((-1000000, h - 2), (0, 2)))
    verify(h, ((h, h, -1000000), (h, h, 100)), ((0, h),))
    verify(h, ((1, h - 1, 1000000),) * 5000, ((0, 2), (5000000000, h - 2)))
    start = h - 7
    cluster = ((start + 2, start + 5, 2), (start, start + 4, -9), (start + 3, start + 3, 7))
    verify(h, cluster, ((-9, 2), (-7, 2), (0, h - 5), (2, 1)))
    verify(h, ((0, h, 32), (h, h, -8), (3, h - 3, 0), (0, h, -32)), ((0, h),))
    verify(h, ((1, h - 1, 17), (h - 1, h, 17), (0, 1, 17), (0, 0, 99)), ((17, h),))
    nested = ((6, h - 6, 9), (0, h, 3), (5, h - 5, -2), (2, h - 2, -10))
    verify(h, nested, ((-9, 2), (-7, 6), (0, h - 12), (3, 4)))
    wraps = ((0, 1, 13), (1, 2, -13), (3, 4, 26), (5, 7, 13),
             (7, 9, -26), (9, h, -13))
    verify(h, wraps, ((-26, 2), (-13, h - 8), (0, 2), (13, 3), (26, 1)))


def repeated_blocks():
    # Each eight-unit block has breakpoints at 0, 2, 4, 5, 7 and 8.
    # Three overlapping loads and one empty interval give 16,384 events.
    blocks = 4096
    rows = []
    counts = Counter()
    for i in range(blocks):
        p = 8 * i
        w = (i * 32749) % 2000001 - 1000000
        v = (i * 7919) % 999983 - 500000
        rows.extend(((p, p + 5, w), (p + 2, p + 7, v),
                     (p + 4, p + 8, -w), (p + 3, p + 3, -1)))
        counts[w] += 2
        counts[w + v] += 2
        counts[v] += 1
        counts[v - w] += 2
        counts[-w] += 1
    Random(11).shuffle(rows)
    for scale in (1, 10**9):
        events = tuple((a * scale, b * scale, w) for a, b, w in rows)
        expected = tuple((key, value * scale) for key, value in sorted(counts.items()))
        verify(8 * blocks * scale, events, expected)


if __name__ == "__main__":
    tiny()
    long_times()
    repeated_blocks()
    print("All duration checks passed")
