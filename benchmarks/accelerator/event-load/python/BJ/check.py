"""Independent tick checks and exact formulas for long schedules."""

import os
import sys
from collections import Counter
from random import Random

sys.path.insert(0, os.path.dirname(__file__))
from candidate import solve


def direct(horizon, events):
    durations = Counter()
    for t in range(horizon):
        value = sum(w for a, b, w in events if a <= t < b)
        durations[value] += 1
    return tuple(sorted(durations.items()))


def verify(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(type(p) is tuple and len(p) == 2 and
               type(p[0]) is int and type(p[1]) is int and p[1] > 0 for p in result)
    assert all(a[0] < b[0] for a, b in zip(result, result[1:]))
    assert sum(d for _, d in result) == horizon
    assert sum(w * d for w, d in result) == sum((b - a) * w for a, b, w in events)
    assert result == expected, (horizon, events[:10], result[:10], expected[:10])


def tiny(rng):
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(0, ((0, 0, -4),), ())
    verify(9, ((0, 4, 3), (4, 9, 3), (2, 7, -3), (2, 7, 3)), ((3, 9),))
    verify(8, ((6, 6, -10), (0, 0, 10), (3, 7, 0)), ((0, 8),))
    for i in range(1000):
        n = rng.randrange(19)
        h = (rng.randrange(40), 2 * n, 2 * n + 1, n // 2)[i % 4]
        events = []
        for _ in range(n):
            if events and rng.randrange(5) == 0:
                a, b, w = rng.choice(events)
                w *= rng.choice((-1, 1))
            else:
                a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
                w = rng.choice((-10**6, -1, 0, 1, 10**6)) if i % 3 == 0 else rng.randrange(-3, 4)
            events.append((a, b, w))
        expected = direct(h, events)
        verify(h, tuple(events), expected)
        if i % 8 == 0:
            rng.shuffle(events)
            verify(h, tuple(events), expected)


def long_cases():
    h = 10**15
    mid = h // 2
    verify(h, (), ((0, h),))
    verify(h, ((0, h, -10**6),), ((-10**6, h),))
    verify(h, ((mid, h, 7), (0, mid, 7), (mid, mid, 42)), ((7, h),))
    verify(h, ((3, h - 3, -10), (9, h - 10, 3), (0, h, 7)),
           ((-3, 13), (0, h - 19), (7, 6)))
    verify(h, ((h - 1, h, -4), (0, h - 1, 5), (mid, h, -5)),
           ((-9, 1), (0, h - mid - 1), (5, mid)))
    verify(h, ((1, h, 83), (2, h - 2, -51), (1, h, -83), (2, h - 2, 51)),
           ((0, h),))
    p = 2**31 - 1
    verify(h, ((3*p, 4*p, 1), (2*p, 3*p, -2), (p, 2*p, -1),
               (0, p, 1), (5*p, 6*p, -2)),
           ((-2, 2*p), (-1, p), (0, h - 5*p), (1, 2*p)))


def many_events(rng):
    # Each nested shell has one tick on each side except for the centre.
    h, n = 10**15, 12000
    shells = []
    expected = Counter()
    level = 0
    for j in range(n):
        weight = rng.randint(-10**6, 10**6)
        shells.append((j, h - j, weight))
        level += weight
        expected[level] += 2 if j + 1 < n else h - 2 * j
    rng.shuffle(shells)
    verify(h, tuple(shells), tuple(sorted(expected.items())))

    # A dense schedule with a narrow occupied range far from zero.
    base = n * 10**6
    events = ((0, 5, 10**6),) * n + ((1, 4, -1), (2, 3, -2))
    verify(5, events, ((base - 3, 1), (base - 1, 2), (base, 2)))


def load_units():
    h = 10**15
    unit = 999983
    # The shared offset makes the absolute loads relatively prime.
    runs = ((0, h, -11), (1, h - 1, unit), (2, h - 2, unit),
            (3, h - 3, -unit), (4, h - 4, -unit))
    verify(h, runs, ((-11, h - 6), (unit - 11, 4), (2 * unit - 11, 2)))
    # A tiny final change rules out scaling, even after many aligned levels.
    verify(h, runs + ((h - 1, h, 1),),
           ((-11, h - 7), (-10, 1), (unit - 11, 4), (2 * unit - 11, 2)))
    for length in (5, 6, 7, 17):
        for scale in (1, 5, 49999):
            special = ((3, 5, -scale), (1, 4, 4*scale), (0, 2, -3*scale))
            verify(length, special, direct(length, special))
    # Three spans allow exactly six slots, including the two extremes.
    for end in (5, 6):
        for scale in (1, 7):
            events = ((2, 4, scale), (4, 6, end * scale))
            verify(6, events, direct(6, events))


if __name__ == "__main__":
    rng = Random(36571)
    tiny(rng)
    long_cases()
    many_events(rng)
    load_units()
    print("All tick comparisons, long schedules and large batches passed.")
