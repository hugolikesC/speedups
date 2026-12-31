"""Independent tests for exact level durations."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def literal(horizon, events):
    durations = {}
    for tick in range(horizon):
        load = sum(w for a, b, w in events if a <= tick < b)
        durations[load] = durations.get(load, 0) + 1
    return tuple(sorted(durations.items()))


def check(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple
    prior = None
    total = 0
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is int and type(duration) is int
        assert duration > 0 and (prior is None or prior < level)
        total += duration
        prior = level
    assert total == horizon
    assert actual == expected, (horizon, events[:5], actual[:8], expected[:8])


def tiny_examples(rng):
    fixed = (
        (0, ()),
        (0, ((0, 0, -1),)),
        (8, ((1, 5, 3), (4, 7, -4))),
        (9, ((0, 9, -8), (0, 9, 8))),
        (7, ((1, 5, -2), (2, 6, -2))),
        (4, ((1, 1, 8), (3, 4, -1))),
        (5, ((0, 5, -1), (1, 4, -1), (2, 3, 1))),
        (10, ((0, 2, 5), (2, 4, 1), (3, 6, -1), (7, 8, 1))),
        (11, ((2, 7, 4), (0, 2, 4), (7, 11, 4), (0, 11, -4))),
        (13, ((1, 6, 2), (4, 8, -2), (1, 6, 2), (4, 8, -2), (1, 6, 2))),
    )
    for h, events in fixed:
        check(h, events, literal(h, events))

    singles = [(a, b, w) for a in range(4) for b in range(a, 4) for w in (-1, 0, 1)]
    for first in singles:
        for second in singles:
            pair = (first, second)
            check(3, pair, literal(3, pair))

    weights = (-1_000_000, -8, -2, -1, 0, 1, 2, 7, 1_000_000)
    for case in range(2400):
        h = rng.randrange(51)
        n = rng.choice((0, 1, 2, 2, 3, 4, 7, 14, 20, 32, 43))
        rows = []
        for i in range(n):
            if i and rng.randrange(5) == 0:
                a, b, w = rng.choice(rows)
                rows.append((a, b, w if i % 2 else -w))
            else:
                a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
                rows.append((a, b, rng.choice(weights)))
        if case % 5 == 0:
            rows.sort()
        elif case % 5 == 1:
            rows.sort(reverse=True)
        events = tuple(rows)
        check(h, events, literal(h, events))


def huge_examples(rng):
    h = 10**15
    mid = h // 2
    check(h, (), ((0, h),))
    check(h, ((h - 9, h, -1_000_000),), ((-1_000_000, 9), (0, h - 9)))
    check(h, ((0, h, -1_000_000),) * 5001, ((-5_001_000_000, h),))
    check(h, ((5, h - 2, -17), (5, h - 2, 15)) * 2049, ((-4098, h - 7), (0, 7)))
    check(h, ((1, 8, 5), (1, 8, -2), (1, 8, -3)), ((0, h),))
    check(h, ((2, h - 2, 5), (3, h - 3, -5)), ((0, h - 2), (5, 2)))
    check(h, ((1, h - 1, 7), (3, h - 3, -10), (4, h - 4, 3)),
          ((-3, 2), (0, h - 6), (7, 4)))
    check(h, ((0, 1, -3), (1, h - 1, 4), (h - 1, h, -3)), ((-3, 2), (4, h - 2)))
    check(h, ((mid, h, -9), (0, mid, -9), (0, h, 5)), ((-4, h),))
    check(h, ((0, h, 2), (0, h, -2), (7, 7, -5), (0, h, 0)), ((0, h),))
    check(h, ((0, h, 1), (0, h, -1), (mid, h, 7)) * 4001,
          ((0, mid), (28007, h - mid)))

    # Shift a small active window far from zero. Only idle duration grows.
    local = tuple((rng.randrange(22), rng.randrange(22, 47), rng.randrange(-6, 9))
                  for _ in range(96))
    shifted = tuple((a + h - 100, b + h - 100, w) for a, b, w in local)
    expected = dict(literal(47, local))
    expected[0] = expected.get(0, 0) + h - 47
    check(h, shifted, tuple(sorted(expected.items())))


def large_examples(rng):
    # Every prefix appears on a band at each end of a nested family.
    # Large positive additions and small negative steps keep prefixes distinct.
    for n, step in ((2048, 17), (2049, 17), (10_009, 1), (10_009, 2**31 - 1)):
        h = 2 * n * step
        rows = []
        bands = []
        level = 0
        for i in range(n):
            w = -(1 + i % 37) if i % 2 else 500_000 + i
            level += w
            rows.append((i * step, h - i * step, w))
            bands.append((level, 2 * step))
        rng.shuffle(rows)
        check(h, tuple(rows), tuple(sorted(bands)))

    # The same signed levels reappear after thousands of other loads.
    rows = tuple((3 * i, 3 * i + 2, i % 5000 - 2500) for i in range(10_000))
    expected = tuple((w, 4 if w else 10_004) for w in range(-2500, 2500))
    check(30_000, rows, expected)
    check(30_000, tuple(reversed(rows)), expected)

    # Disjoint short windows permit independent per-tick answers even
    # with more than 4,096 distinct times and a huge combined horizon.
    horizon = 10**15
    count, width = 257, 23
    durations = {0: horizon - count * width}
    rows = []
    for j in range(1, count + 1):
        offset = j * (1 << 38)
        local = []
        for start in range(width):
            end = rng.randrange(start + 1, width + 1)
            charge = rng.randrange(1, 1_000_001)
            local.append((start, end, charge))
            local.append((start, rng.randrange(start, width + 1), -charge))
        local.extend(((3, width, 7), (3, width, -7), (0, width, 0)))
        for load, duration in literal(width, local):
            durations[load] = durations.get(load, 0) + duration
        rows.extend((a + offset, b + offset, w) for a, b, w in local)
    rng.shuffle(rows)
    check(horizon, tuple(rows), tuple(sorted(durations.items())))


if __name__ == "__main__":
    rng = Random(734509)
    tiny_examples(rng)
    huge_examples(rng)
    large_examples(rng)
    print("Passed 2400 random timelines, 900 ordered pairs, fixed cases and large checks")
