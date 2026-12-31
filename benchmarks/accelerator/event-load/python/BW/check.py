"""Independent per-tick checks and exact interval families with known totals."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def per_tick(horizon, events):
    counts = {}
    for tick in range(horizon):
        load = sum(w for start, end, w in events if start <= tick < end)
        counts[load] = counts.get(load, 0) + 1
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple
    for item in actual:
        assert type(item) is tuple and len(item) == 2
        assert type(item[0]) is int and type(item[1]) is int and item[1] > 0
    assert all(a[0] < b[0] for a, b in zip(actual, actual[1:]))
    assert sum(d for _, d in actual) == horizon
    assert actual == expected, (horizon, len(events), actual[:8], expected[:8])


def tiny():
    rng = Random(1714)
    for i in range(800):
        n = rng.randrange(24)
        h = (rng.randrange(50), 3*n, 3*n + 1, rng.randrange(8))[i % 4]
        rows = []
        for _ in range(n):
            if rows and rng.randrange(5) == 0:
                a, b, w = rng.choice(rows)
                if rng.randrange(2):
                    w = -w
            else:
                a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
                w = rng.choice((-1000000, 1000000, -2, -1, 0, 1, 2, rng.randrange(-99, 100)))
            rows.append((a, b, w))
        events = tuple(rows)
        verify(h, events, per_tick(h, events))

    # Exhaust the two-event shortcut over all endpoints and sign combinations.
    options = [(a, b, w) for a in range(4) for b in range(a, 4) for w in (-1, 0, 1)]
    for first in options:
        for second in options:
            pair = (first, second)
            verify(3, pair, per_tick(3, pair))


def analytic():
    verify(0, ((0, 0, -1),), ())
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    h = 10**15
    verify(h, (), ((0, h),))
    verify(h, ((h-1, h, -1000000),), ((-1000000, 1), (0, h-1)))
    verify(h, ((0, h, 30), (0, h, -30), (h, h, 7), (1, h, 0)), ((0, h),))
    nested = ((40, h-40, 3), (10, h-10, -2), (30, h-30, -6), (20, h-20, 5))
    verify(h, nested, ((-3, 20), (-2, 20), (0, h-60), (3, 20)))
    half = h // 2
    touching = ((0, half, -1), (half, h, -1), (0, h, 1), (half, h, 5), (half, h, 5))
    verify(h, touching, ((0, half), (10, half)))
    verify(h, ((1, h-1, 7), (h-1, h, -8), (1, h-1, -10), (0, 1, -8)),
           ((-8, 2), (-3, h-2)))
    repeats = ((0, h, 1000000), (1, h-1, -1000000)) * 4097
    verify(h, repeats, ((0, h-2), (4097000000, 2)))


def boundaries():
    # Cross the time cutoff by adding a single idle tick. The two load
    # spacings select different merges just as the partial table fills.
    for n in (511, 512, 513):
        for spacing in (2, 3):
            events = tuple((3*i, 3*i+3, (i+1)*spacing) for i in reversed(range(n)))
            expected = tuple(((i+1)*spacing, 3) for i in range(n))
            verify(3*n, events, expected)
            verify(3*n+1, events, ((0, 1),) + expected)


def large_families():
    # A staircase visits each level for one tick on each side of its peak.
    size = 12001
    h = 2 * size
    offset = -(size // 2)
    rows = [(i, h-i, 1) for i in range(size)]
    rows.append((0, h, offset))
    rng = Random(8301)
    rng.shuffle(rows)
    verify(h, tuple(rows), tuple((offset+i, 2) for i in range(1, size+1)))

    # Each group has 1024 disjoint slots. Slot k leaves k idle ticks and
    # contributes a load with ten low zero bits. One slot itself has zero load.
    stride = 1 << 36
    groups = 12
    width = 1024
    rows = []
    for i in range(groups * width):
        k = i % width
        rows.append((i * stride, (i+1) * stride - k, (k-512) * 1024))
    rng.shuffle(rows)
    expected = []
    for k in range(width):
        duration = stride - k
        if k == 512:
            duration += width * (width-1) // 2
        expected.append(((k-512) * 1024, duration * groups))
    verify(groups * width * stride, tuple(rows), tuple(expected))


if __name__ == "__main__":
    tiny()
    analytic()
    boundaries()
    large_families()
    print("800 random, 900 exhaustive, 9 analytic, 12 boundary and 2 large cases passed")
