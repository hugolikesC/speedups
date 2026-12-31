"""Local checks for exact signed load durations."""

import sys
from collections import Counter
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def direct(horizon, events):
    counts = Counter(
        sum(weight for start, end, weight in events if start <= t < end)
        for t in range(horizon)
    )
    return tuple(sorted(counts.items()))


def check(horizon, events, expected=None):
    if expected is None:
        expected = direct(horizon, events)
    reply = solve(horizon, events)
    assert type(reply) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 for pair in reply)
    assert all(type(k) is int and type(d) is int and d > 0 for k, d in reply)
    assert all(a[0] < b[0] for a, b in zip(reply, reply[1:]))
    assert sum(d for _, d in reply) == horizon
    assert sum(k * d for k, d in reply) == sum((b - a) * w for a, b, w in events)
    assert reply == expected, (horizon, len(events), reply[:12], expected[:12])
    return reply


def tiny():
    check(0, ())
    check(0, ((0, 0, -10),))
    check(7, ())
    check(5, ((2, 4, -3),))
    check(5, ((2, 4, 3),))
    check(6, ((0, 6, 0),))
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(6, ((2, 2, 11), (2, 5, -1), (0, 6, -1), (2, 5, -1), (2, 5, 1)))
    check(5, ((0, 2, -3), (0, 2, 5), (2, 5, 1), (2, 5, 1), (5, 5, 9)))

    rng = Random(998037)
    for _ in range(800):
        horizon = rng.randrange(42)
        events = []
        for _ in range(rng.randrange(45)):
            if events and rng.randrange(5) == 0:
                a, b, weight = rng.choice(events)
                if rng.randrange(2):
                    weight = -weight
            else:
                a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
                weight = rng.choice((-10**6, -2, -1, 0, 1, 2, 10**6, rng.randint(-70, 70)))
            events.append((a, b, weight))
        check(horizon, tuple(events))


def boundary_switch():
    # Cover 511 distinct endpoints, then add two at once. Reuse earlier
    # endpoints in the unsorted remainder and compare both storage choices.
    rng = Random(703)
    events = tuple((i, i + 298, 1 + i % 5) for i in range(255))
    events += ((0, 255, -17), (256, 257, -3))
    for _ in range(75):
        left, right = sorted((rng.randrange(601), rng.randrange(601)))
        events += ((left, right, rng.randint(-50, 50)),)
    expected = direct(600, events)
    check(600, events, expected)
    check(600, events + ((500, 500, 1),) * (600 - len(events)), expected)


def analytic():
    h = 10**15
    a, b = 123456789012345, h - 23
    check(h, (), ((0, h),))
    check(h, ((0, h, -10**6),), ((-10**6, h),))
    check(h, ((a, b, 4), (b, b, 1), (a, b, -4)), ((0, h),))
    check(h, ((b, h, -4), (0, a, 3), (a, b, 3)), ((-4, h - b), (3, b)))
    check(h, ((a + 1, b - 1, -5), (0, h, -2), (a, b, 7)),
          ((-2, h - b + a), (0, b - a - 2), (5, 2)))
    check(h, ((0, h, 10**6),) * 5000, ((5 * 10**9, h),))

    # A balanced prefix occupies only two keys. The active nested intervals
    # then visit each positive level for two ticks, even across the key cap.
    prefix = ((1, 2, 19), (1, 2, -19)) * 300
    for k in (255, 256, 257, 511, 512, 513, 1025):
        events = prefix + tuple((i, 2 * k - i, 1) for i in range(k))
        check(h, events, ((0, h - 2 * k),) + tuple((i, 2) for i in range(1, k + 1)))

    # Dense boundaries, repeated levels, and a second pass through the spill.
    dense = tuple((i, i + 1, i % 700 - 350) for i in range(1400))
    check(1400, dense, tuple((i, 2) for i in range(-350, 350)))

    # Disjoint blocks give known durations even when delivered out of order.
    # Zero first appears after many distinct levels and recurs in the tail.
    events = []
    expected = []
    end = 0
    for i in range(12000):
        width = (1 + i % 5) * (2**31 - 1)
        events.append((end, end + width, i - 6000))
        expected.append((i - 6000, width))
        end += width
    assert end < h
    expected[6000] = (0, expected[6000][1] + h - end)
    Random(859).shuffle(events)
    saved = check(h, tuple(events), tuple(expected))
    check(h, tuple(reversed(events)), tuple(expected))
    assert saved == tuple(expected)


if __name__ == '__main__':
    tiny()
    boundary_switch()
    analytic()
    print('Passed 800 randomized cases and all targeted checks.')
