"""Independent per-tick checks and closed examples for very long timelines."""

import sys
from collections import Counter
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _bucket_shift, solve


def compare(horizon, events, expected):
    before = tuple((a, b, v) for a, b, v in events)
    result = solve(horizon, events)
    assert events == before
    assert type(result) is tuple and len(result) == len(expected)
    previous = None
    total = 0
    for row, expected_row in zip(result, expected):
        assert type(row) is tuple and len(row) == 2
        level, width = row
        assert type(level) is int and type(width) is int and width > 0
        assert previous is None or previous < level
        assert row == expected_row, (horizon, row, expected_row)
        total += width
        previous = level
    assert total == horizon


def literal(horizon, events):
    observed = Counter()
    for t in range(horizon):
        observed[sum(v for a, b, v in events if a <= t < b)] += 1
    return tuple(sorted(observed.items()))


def tiny():
    rng = Random(513908)
    for i in range(700):
        horizon = rng.randrange(48)
        events = []
        for _ in range(rng.randrange(24)):
            a, b = sorted((rng.randrange(horizon+1), rng.randrange(horizon+1)))
            v = rng.choice((-1000000, -2, -1, 0, 1, 2, 1000000, rng.randrange(-50, 51)))
            events.append((a, b, v))
            if rng.randrange(8) == 0:
                events.append((a, b, -v))
        rng.shuffle(events)
        events = tuple(events)
        expected = literal(horizon, events)
        compare(horizon, events, expected)
        if i < 80:
            # Retain a known tiny histogram while forcing large timestamps.
            origin, scale = 10**14 + 7, 10**12 + 39
            shifted = tuple((origin + a * scale, origin + b * scale, v)
                            for a, b, v in events)
            long_expected = Counter({v: d * scale for v, d in expected})
            long_expected[0] += origin + 19
            compare(origin + horizon * scale + 19, shifted,
                    tuple(sorted(long_expected.items())))


def boundaries():
    compare(0, (), ())
    compare(0, ((0, 0, 2),), ())
    compare(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    compare(4, ((2, 4, -1), (0, 2, -2)), ((-2, 2), (-1, 2)))
    h = 10**15
    compare(h, (), ((0, h),))
    compare(h, ((1, h-1, 0), (h, h, 17)), ((0, h),))
    compare(h, ((0, h, -4),), ((-4, h),))
    compare(h, ((1, h, -1000000),), ((-1000000, h-1), (0, 1)))
    compare(h, ((h-1, h, 1000000),), ((0, h-1), (1000000, 1)))
    compare(h, ((h-30, h-5, -999999), (h-37, h-11, 999999)),
            ((-999999, 6), (0, h-13), (999999, 7)))
    nested = ((3, h-3, 13), (0, h, -2), (2, h-2, 8), (5, h-5, -7),
              (3, h-3, -13), (h-5, h-5, 19))
    compare(h, nested, ((-2, 4), (-1, h-10), (6, 6)))
    p = h // 2
    balanced = ((p, h, 6), (0, p, 6), (p, p, 99), (0, h, -6),
                (0, p, -8), (p, h, -8))
    compare(h, balanced, ((-8, h),))


def nested_levels():
    # Each level occurs on two symmetric strips, including the central pair.
    n = 4096
    for unit in (1, 10**11):
        h = 2 * unit * n
        events = tuple((i * unit, h - i * unit, 1000000) for i in range(n))
        expected = tuple(((i + 1) * 1000000, 2 * unit) for i in range(n))
        compare(h, events, expected)
        if unit == 1:
            # One extra idle tick crosses the dense table threshold.
            compare(h + 1, events, ((0, 1),) + expected)


def dispersed():
    # Within each slot only one local event can overlap a half-wide baseline.
    # Many keys share their low bits and repeat after the map has flushed.
    n = 12288
    slot = 1 << 36
    h = n * slot
    events = [(0, h // 2, -2), (h // 2, h, 3)]
    expected = Counter()
    for i in range(n):
        base = -2 if i < n // 2 else 3
        start = i * slot
        length = slot if i % 5 == 0 else slot // 2 + i
        load = (i % 3072 - 1536) * 512
        events.append((start, start + length, load))
        expected[base] += slot - length
        expected[base + load] += length
    Random(715).shuffle(events)
    shuffled = tuple(events)
    ordered = tuple(sorted(events))
    assert _bucket_shift(h, shuffled) > 0 and _bucket_shift(h, ordered) == 0
    answer = tuple(sorted(expected.items()))
    compare(h, shuffled, answer)
    compare(h, ordered, answer)


if __name__ == "__main__":
    tiny()
    boundaries()
    nested_levels()
    dispersed()
