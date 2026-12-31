"""Exact controls for the load-duration sweep."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def per_tick(horizon, events):
    counts = {}
    for t in range(horizon):
        load = sum(w for a, b, w in events if a <= t < b)
        counts[load] = counts.get(load, 0) + 1
    return tuple(sorted(counts.items()))


def check(horizon, events, expected):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    previous = None
    elapsed = area = 0
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        value, duration = pair
        assert type(value) is int and type(duration) is int and duration > 0
        assert previous is None or previous < value
        previous = value
        elapsed += duration
        area += value * duration
    assert elapsed == horizon
    assert area == sum((b - a) * w for a, b, w in events)
    assert answer == expected, (horizon, len(events), answer[:8], expected[:8])


def small_cases():
    check(0, ((0, 0, -5),), ())
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    rng = Random(613481)
    for trial in range(640):
        horizon = rng.randrange(35)
        events = []
        for i in range(rng.randrange(44)):
            if i and rng.randrange(5) == 0:
                a, b, w = rng.choice(events)
                if rng.randrange(2):
                    w = -w
            else:
                a = rng.randrange(horizon + 1)
                b = rng.randrange(horizon + 1)
                if a > b:
                    a, b = b, a
                w = rng.choice((-1000000, -2, -1, 0, 1, 3, 1000000, rng.randrange(-50, 51)))
            events.append((a, b, w))
        rng.shuffle(events)
        events = tuple(events)
        expected = per_tick(horizon, events)
        check(horizon, events, expected)
        if trial % 8 == 0:
            # Reflect, reverse and stretch the same independent oracle.
            unit = 10**12 + 7
            stretched = tuple(
                ((horizon - b) * unit, (horizon - a) * unit, w)
                for a, b, w in reversed(events)
            )
            check(horizon * unit, stretched, tuple((k, t * unit) for k, t in expected))


def large_times():
    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((0, h, -1000000),), ((-1000000, h),))
    check(h, ((h, h, 17), (0, h, 0)), ((0, h),))
    nested = ((1, h - 1, 5), (2, h - 2, -9), (3, h - 3, 10))
    check(h, nested, ((-4, 2), (0, 2), (5, 2), (6, h - 6)))
    touching = ((0, h // 2, 7), (h // 2, h, 7), (h // 4, 3 * h // 4, -7))
    check(h, touching, ((0, h // 2), (7, h // 2)))

    # Hundreds of opposite pairs share the same two boundaries.
    u = h // 10
    balanced = tuple((u, 5 * u, sign * i) for i in range(1, 301) for sign in (-1, 1))
    check(h, balanced, ((0, h),))
    extra = ((2 * u, 6 * u, 12), (6 * u, 8 * u, 12), (5 * u, 9 * u, -12))
    check(h, balanced + extra, ((-12, u), (0, 6 * u), (12, 3 * u)))

    # Repeated starts give way to new times. The constant background
    # remains live after the time table fills and through the last gap.
    u = 10**12
    recurring = ((0, 400 * u, 1),) * 700
    later = tuple((i * u, (i + 1) * u, i) for i in range(350))
    expected = ((0, u), (700, 51 * u)) + tuple((700 + i, u) for i in range(1, 350))
    check(401 * u, recurring + later, expected)


def many_levels():
    # Independent mixed-sign overlaps with ties on both sides of the
    # aggregation limit. Scaling keeps every level and stretches its span.
    rng = Random(9851)
    rows = []
    for _ in range(541):
        a, b = sorted((rng.randrange(194), rng.randrange(194)))
        rows.append((a, b, rng.randrange(-1000000, 1000001)))
    expected = per_tick(193, rows)
    assert len(expected) > 160
    for scale in (1, 10**12):
        events = tuple((a * scale, b * scale, w) for a, b, w in rows)
        check(193 * scale, events, tuple((k, t * scale) for k, t in expected))

    # Two simultaneous starts per tick combine to increase the load by one.
    dense = tuple((i, 301, w) for i in range(301) for w in (-1, 2))
    check(301, dense, tuple((i, 1) for i in range(1, 302)))

    # Widely separated, tied boundary times. One spacing also forces
    # equal integer hashes on Python builds using a 31-bit modulus.
    for u in (1 << 30, (1 << 31) - 1):
        staircase = tuple((i * u, 641 * u, w) for i in range(640, 0, -1) for w in (4, -5))
        check(642 * u, staircase, tuple((i, u) for i in range(-640, 0)) + ((0, 2 * u),))

    # Every nested layer owns two equal strips. The innermost layer
    # has one strip of double width. Prefix loads strictly increase.
    n = 10007
    unit = 10**10
    h = (2 * n + 2) * unit
    rows = []
    expected = [(0, 2 * unit)]
    level = 0
    for i in range(n):
        weight = 17 + (i * 31337) % 999983
        edge = (i + 1) * unit
        rows.append((edge, h - edge, weight))
        level += weight
        expected.append((level, 2 * unit))
    check(h, tuple(rows[1::2] + rows[::2][::-1]), tuple(expected))


if __name__ == "__main__":
    small_cases()
    large_times()
    many_levels()
    print("Verified 640 random cases, 80 transformations and exact boundary controls")
