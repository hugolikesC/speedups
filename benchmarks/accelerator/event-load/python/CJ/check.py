"""Independent checks for signed event totals on dense and sparse timelines."""

from collections import Counter
from itertools import combinations_with_replacement, permutations
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(horizon, events):
    assert horizon < 1000
    histogram = Counter()
    for tick in range(horizon):
        histogram[sum(w for a, b, w in events if a <= tick < b)] += 1
    return tuple(sorted(histogram.items()))


def verify(horizon, events, expected):
    assert 0 <= horizon <= 10**15 and len(events) <= 200000
    assert all(0 <= a <= b <= horizon and abs(w) <= 1000000 for a, b, w in events)
    got = solve(horizon, events)
    assert type(got) is tuple
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert all(p[0] < q[0] for p, q in zip(got, got[1:]))
    assert sum(d for _, d in got) == horizon
    assert got == expected, (horizon, events[:8], got[:8], expected[:8])


def small():
    verify(0, (), ())
    verify(0, ((0, 0, 1),), ())
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    tied = ((0, 3, 4), (2, 3, -4), (3, 7, -1), (3, 7, 1), (3, 3, -999))
    for order in permutations(tied):
        for h in (10, 11):
            verify(h, order, literal(h, order))

    # Exhaust both paths for all pairs of three-tick intervals over
    # these weights. Stretching every tick preserves the active sets.
    catalog = [(a, b, w) for a in range(4) for b in range(a, 4) for w in (-1, 0, 1)]
    for events in combinations_with_replacement(catalog, 2):
        expected = literal(3, events)
        verify(3, events, expected)
        expanded = tuple((7*a, 7*b, w) for a, b, w in reversed(events))
        verify(21, expanded, tuple((v, 7*d) for v, d in expected))

    rng = Random(38437)
    for trial in range(800):
        n = rng.randrange(25)
        h = rng.choice((0, 1, max(2*n-1, 0), 2*n, 2*n+1, rng.randrange(100)))
        rows = []
        for _ in range(n):
            if rows and rng.randrange(4) == 0:
                a, b, weight = rng.choice(rows)
                if rng.randrange(2):
                    weight = -weight
            else:
                a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
                weight = rng.choice((-1000000, 1000000, 0, -1, -2, 3, rng.randrange(-40, 41)))
            rows.append((a, b, weight))
        rng.shuffle(rows)
        events = tuple(rows)
        expected = literal(h, events)
        verify(h, events, expected)
        if trial % 13 == 0:
            # Scale time and reverse both event order and the signs.
            factor = 100000000003
            scaled = tuple((a * factor, b * factor, -w) for a, b, w in reversed(events))
            verify(h * factor, scaled, tuple((-v, d * factor) for v, d in reversed(expected)))


def large_times():
    h = 10**15
    mid = h // 2
    verify(h, (), ((0, h),))
    verify(h, ((h - 3, h, -7),), ((-7, 3), (0, h - 3)))
    verify(h, ((h, h, 10), (1, mid, 0)), ((0, h),))
    verify(h, ((0, h, 9), (0, h, -9)), ((0, h),))
    nested = ((2, h - 2, 3), (1, h - 1, -10), (3, h - 3, 11), (0, h, 7))
    verify(h, nested, ((-3, 2), (0, 2), (7, 2), (11, h - 6)))
    balanced = ((mid, h, 5), (0, mid, 5), (mid - 5, mid + 5, 10),
                (mid - 5, mid + 5, -10), (mid, mid, -1000000))
    verify(h, balanced, ((5, h),))
    prefix = ((90, h, 8), (25, 30, 4), (60, 90, 8), (0, 10, -2), (50, 80, -5))
    verify(h, prefix, ((-5, 10), (-2, 10), (0, 35), (3, 20), (4, 5), (8, h - 80)))
    verify(h, ((1, h, -1000000),) * 3001, ((-3001000000, h - 1), (0, 1)))


def large_batches():
    # Each nested prefix appears for one interval on each side of the
    # midpoint. The input order deliberately differs from nesting order.
    rng = Random(314117)
    n = 10007
    rows = []
    totals = Counter()
    level = 0
    for i in range(n):
        weight = -(17 + i % 5) if i % 4 == 0 else 11 + i % 7
        rows.append((i, 2*n - i, weight))
        level += weight
        totals[level] += 2
    rng.shuffle(rows)
    for scale in (1, 10000000001):
        events = tuple((a * scale, b * scale, w) for a, b, w in rows)
        expected = tuple((v, d * scale) for v, d in sorted(totals.items()))
        verify(2*n * scale, events, expected)

    # Disjoint jobs revisit levels after several batches of distinct loads.
    rows = []
    totals = Counter()
    h = 10**15
    totals[0] = h
    for i in range(12017):
        start = i * 19
        width = i % 13 + 1
        weight = i % 3001 - 1500
        rows.append((start, start + width, weight))
        totals[weight] += width
        totals[0] -= width
    rng.shuffle(rows)
    verify(h, tuple(rows), tuple(sorted(totals.items())))

    # The idle gap is the 1024th level when the first overlap arrives.
    # Subsequent spans revisit both zero and the first level.
    prefix = tuple((2*i, 2*i + 1, i + 1) for i in range(1023))
    suffix = ((2050, 2060, 1), (2052, 2058, -1), (2058, 2070, -2), (2060, 2070, 2))
    expected = ((-1, 2), (0, h - 1027), (1, 3)) + tuple((w, 1) for w in range(2, 1024))
    verify(h, suffix + prefix[::-1], expected)


if __name__ == "__main__":
    small()
    large_times()
    large_batches()
