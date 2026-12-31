"""Check occupied load durations using direct ticks and known large profiles."""

from collections import Counter
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def per_tick(horizon, events):
    levels = Counter(
        sum(load for a, b, load in events if a <= tick < b)
        for tick in range(horizon)
    )
    return tuple(sorted(levels.items()))


def verify(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple
    previous = None
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is type(duration) is int and duration > 0
        assert previous is None or previous < level
        previous = level
    assert sum(duration for _, duration in actual) == horizon
    assert sum(k * d for k, d in actual) == sum((b - a) * w for a, b, w in events)
    assert actual == expected, (horizon, events[:8], expected[:8], actual[:8])


def tiny():
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(0, ((0, 0, 19),), ())
    verify(13, (), ((0, 13),))
    verify(5, ((1, 4, -2),), ((-2, 3), (0, 2)))
    verify(5, ((1, 4, 7),), ((0, 2), (7, 3)))
    verify(5, ((0, 5, -9),), ((-9, 5),))
    verify(5, ((5, 5, -9),), ((0, 5),))
    verify(5, ((2, 5, 0),), ((0, 5),))

    rng = Random(732981)
    signed = (-1_000_000, -101, -2, -1, 0, 1, 2, 101, 1_000_000)
    for _ in range(640):
        horizon = rng.randrange(42)
        items = []
        for _ in range(rng.randrange(33)):
            mode = rng.randrange(8)
            if items and mode < 2:
                a, b, w = rng.choice(items)
                items.append((a, b, -w if mode else w))
                continue
            a = rng.randrange(horizon + 1)
            b = rng.randrange(horizon + 1)
            if items and mode == 2:
                a = rng.choice(items)[1]
            w = rng.choice(signed) if mode < 6 else rng.randint(-1_000_000, 1_000_000)
            items.append((min(a, b), max(a, b), w))
        rng.shuffle(items)
        events = tuple(items)
        expected = per_tick(horizon, events)
        verify(horizon, events, expected)
        verify(horizon, events[::-1], expected)

    # Force interleaved collisions among signed levels and idle time on
    # both sides of the threshold for the dense difference array.
    for width in (1, 2, 3, 5):
        events = tuple(
            (i * width, (i + 1) * width, 75 * (i % 7 - 3))
            for i in reversed(range(37))
        )
        horizon = 37 * width
        expected = per_tick(horizon, events)
        for order in (events, events[::-1], events[::2] + events[1::2]):
            verify(horizon, order, expected)

    # A late overlap must invalidate the shortcut before any duration
    # has been recorded. Insert both gaps and zero-width events too.
    ordered = tuple((5 * i + 1, 5 * i + 4, i - 12) for i in range(25))
    for tail in (((124, 124, 99), (127, 131, -1)), ((123, 127, 23),)):
        events = ordered + tail
        expected = per_tick(133, events)
        verify(133, events, expected)
        verify(133, events[::-1], expected)


def large():
    h = 10**15
    a, b = 17_000_000_000_013, 229_000_000_000_079
    nested = ((b, h - b, 3), (0, h, 5), (a, h - a, -8), (b, b, -90))
    verify(h, nested, ((-3, 2 * (b - a)), (0, h - 2 * b), (5, 2 * a)))

    touching = ((a, h, -7), (b, h, 1_000_000), (0, a, -7), (b, h, -1_000_000))
    verify(h, touching, ((-7, h),))

    w = 1_000_000
    boundaries = ((h - 1, h, -w), (2, h - 2, w), (1, 2, -w),
                  (h - 2, h - 1, -w), (0, 1, w))
    verify(h, boundaries, ((-w, 3), (w, h - 3)))

    k = h // 7
    overlapping = ((2 * k, 5 * k, -4), (k, 4 * k, 3))
    verify(h, overlapping, ((-4, k), (-1, 2 * k), (0, h - 4 * k), (3, k)))

    power = 1 << 49
    verify(power, ((0, power, -1), (a, a, 1)), ((-1, power),))
    verify(h, ((a, b, w), (a, b, -w), (0, h, 0)), ((0, h),))


def many():
    # Increasing loads make the expected order immediate. The duration
    # of each outer band is twice its width, with one central remainder.
    # All loads map to the same slot, including on the descending side.
    h = 10**15
    n = 12_000
    events = []
    expected = []
    start = level = 0
    for i in range(n):
        weight = 4093 * (1 + (37 * i) % 244)
        assert 0 < weight <= 1_000_000 and start < h - start
        events.append((start, h - start, weight))
        level += weight
        width = 10**10 + 17 + i
        duration = 2 * width if i < n - 1 else h - 2 * start
        expected.append((level, duration))
        start += width
    assert level > 2**32
    scrambled = tuple(events[1::2] + events[::2][::-1])
    verify(h, scrambled, tuple(expected))


if __name__ == "__main__":
    tiny()
    large()
    many()
    print("Passed 640 random timelines in both orders, boundary cases and 12,000 nested events")
