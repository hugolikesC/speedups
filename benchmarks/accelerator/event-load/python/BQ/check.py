"""Independent per-tick and analytic checks for the load-duration sweep."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(horizon, events):
    by_level = {}
    for tick in range(horizon):
        load = sum(w for a, b, w in events if a <= tick < b)
        by_level[load] = by_level.get(load, 0) + 1
    return tuple(sorted(by_level.items()))


def check(horizon, events, expected):
    got = solve(horizon, events)
    assert type(got) is tuple
    last = None
    covered = 0
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        level, width = pair
        assert type(level) is int and type(width) is int and width > 0
        assert last is None or level > last
        covered += width
        last = level
    assert covered == horizon
    assert got == expected, (horizon, len(events), got[:10], expected[:10])


def random_examples():
    rng = Random(91763)
    for trial in range(800):
        horizon = rng.randrange(41)
        records = []
        for i in range(rng.randrange(24)):
            mode = rng.randrange(10)
            if records and mode <= 2:
                a, b, w = rng.choice(records)
                if mode == 0:
                    w = -w
                elif mode == 1:
                    a, b = b, rng.randint(b, horizon)
            else:
                a, b = sorted((rng.randint(0, horizon), rng.randint(0, horizon)))
                if trial % 3:
                    w = rng.randrange(-8, 9)
                else:
                    w = rng.randint(-1_000_000, 1_000_000)
                if mode == 3:
                    b = a
            records.append((a, b, w))
        rng.shuffle(records)
        events = tuple(records)
        expected = reference(horizon, events)
        check(horizon, events, expected)
        check(horizon, events[::-1], expected)
        # Stretch the same schedule to force the sparse walk without
        # increasing the independent reference's tick count.
        if horizon and trial % 4 == 0:
            factor = 10**11 + 7
            stretched = tuple((a * factor, b * factor, w) for a, b, w in events)
            scaled = tuple((key, width * factor) for key, width in expected)
            check(horizon * factor, stretched, scaled)


def boundaries():
    check(0, (), ())
    check(0, ((0, 0, -1), (0, 0, 1)), ())
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    for h in (1, 9):
        for a in range(h + 1):
            for b in range(a, h + 1):
                for w in (-1_000_000, 0, 1_000_000):
                    events = ((a, b, w),)
                    check(h, events, reference(h, events))

    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((7, h - 11, -999999),), ((-999999, h - 18), (0, 18)))
    check(h, ((0, h, 15), (0, h, -15), (9, 9, 7), (0, h, 0)), ((0, h),))
    nested = ((7, h - 7, 4), (0, h, 8), (3, h - 3, -12), (h, h, 77))
    check(h, nested, ((-4, 8), (0, h - 14), (8, 6)))
    split = h // 3
    balanced = ((split, h, 4), (0, split, -3), (0, split, 7), (split, split, -5))
    check(h, balanced, ((4, h),))
    check(h, ((split, h, 6), (0, split, -6)), ((-6, split), (6, h - split)))
    isolated = ((25, 29, -4), (10, 20, 3), (0, h, 0), (21, 25, -4), (30, 30, 99))
    check(h, isolated, ((-4, 8), (0, h - 18), (3, 10)))
    late = ((h - 9, h, -3), (h - 12, h - 3, 3))
    check(h, late + isolated, ((-4, 8), (-3, 3), (0, h - 24), (3, 13)))
    # Adjacent regions with net loads beyond the signed 32-bit range.
    many = ((split, h, -1_000_000), (0, split, 1_000_000)) * 2200
    check(h, many, ((-2_200_000_000, h - split), (2_200_000_000, split)))


def all_pairs():
    # With two events the strategy changes between horizons four and five.
    for h in (4, 5):
        choices = [
            (a, b, w)
            for a in range(h + 1)
            for b in range(a, h + 1)
            for w in (-1, 0, 1)
        ]
        for first in choices:
            for second in choices:
                pair = (first, second)
                check(h, pair, reference(h, pair))


def colliding_nested():
    # Every prefix load has the same slot. Successive groups of five
    # intervals add 15 multiples of 4093. Each depth occurs at both ends.
    n = 10007
    for stride, h in ((2**32, 10**15), (1, 2 * n)):
        records = tuple(
            ((i + 1) * stride, h - (i + 1) * stride, 4093 * (1 + i % 5))
            for i in range(n)
        )
        events = records[::2] + records[-2::-2]
        assert len(events) == n
        expected = []
        for depth in range(n + 1):
            groups, r = divmod(depth, 5)
            load = 4093 * (15 * groups + r * (r + 1) // 2)
            width = 2 * stride if depth < n else h - 2 * n * stride
            if width:
                expected.append((load, width))
        check(h, events, tuple(expected))


if __name__ == "__main__":
    boundaries()
    all_pairs()
    random_examples()
    colliding_nested()
