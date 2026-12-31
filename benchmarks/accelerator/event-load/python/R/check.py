"""Independent timeline and closed-form checks for the load histogram."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from candidate import solve


def direct(horizon, events):
    assert horizon <= 100
    counts = {}
    for tick in range(horizon):
        net = sum(w for a, b, w in events if a <= tick < b)
        counts[net] = counts.get(net, 0) + 1
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple and len(result) == len(expected)
    previous = None
    total = 0
    for pair, target in zip(result, expected):
        assert type(pair) is tuple and len(pair) == 2
        level, length = pair
        assert type(level) is int and type(length) is int
        assert length > 0 and (previous is None or previous < level)
        assert pair == target, (horizon, len(events), pair, target)
        total += length
        previous = level
    assert total == horizon


def tiny():
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(0, ((0, 0, -1),), ())
    verify(9, ((2, 4, 2), (4, 7, 2), (1, 8, 0)), ((0, 4), (2, 5)))
    verify(7, ((1, 4, -1), (4, 6, -2)), ((-2, 2), (-1, 3), (0, 2)))
    verify(4, ((0, 4, 10**6),) * 4100, ((4_100_000_000, 4),))
    rng = random.Random(89037)
    choices = (-1000000, -9, -2, -1, 0, 1, 2, 33, 1000000)
    for trial in range(768):
        horizon = rng.randrange(61)
        rows = []
        for _ in range(rng.randrange(32)):
            if rows and rng.randrange(5) == 0:
                a, b, weight = rng.choice(rows)
                weight *= rng.choice((-1, 1))
            else:
                a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
                weight = rng.choice(choices) if trial % 2 else rng.randint(-1000000, 1000000)
            rows.append((a, b, weight))
        expected = direct(horizon, rows)
        verify(horizon, tuple(rows), expected)
        verify(horizon, tuple(reversed(rows)), expected)


def wide():
    h = 10**15
    verify(h, (), ((0, h),))
    verify(h, ((0, 0, 4), (0, h, 0), (h, h, 7)), ((0, h),))
    verify(h, ((1, h-1, 1000000), (1, h-1, -1000000)), ((0, h),))
    verify(h, ((h-3, h, -1000000), (0, h-2, 1000000)),
           ((-1000000, 2), (0, 1), (1000000, h-3)))
    verify(h, ((0, h, -2), (7, h-3, 1), (10, h-10, 3)),
           ((-2, 10), (-1, 10), (2, h-20)))
    verify(h, ((h//2, h, -9), (0, h//2, 5), (0, h, 9), (h//2, h, 5)),
           ((5, h//2), (14, h//2)))
    verify(h, ((0, h, 1000000),) * 4097 + ((h-1, h, -1),),
           ((4_096_999_999, 1), (4_097_000_000, h-1)))


def nested(n, stride, horizon):
    # Each new interval adds a strictly negative weight. The two uncovered
    # edges of the previous interval contribute exactly one stride each.
    events = []
    expected = []
    level = 0
    for i in range(n):
        weight = -((1 + i % 3) << 18)
        edge = stride * i
        events.append((edge, horizon - edge, weight))
        level += weight
        length = 2 * stride if i + 1 < n else horizon - 2 * edge
        expected.append((level, length))
    scrambled = tuple(events[::2] + events[1::2])
    verify(horizon, scrambled, tuple(reversed(expected)))


def separated():
    h = 10**15
    n = 2431
    rows = tuple((3*i, 3*i + 1, 1 + i % 733) for i in range(n))
    # Stride 733 determines exactly how often each weight occurs.
    totals = ((0, h-n),) + tuple((w, 1 + (n-w)//733) for w in range(1, 734))
    verify(h, rows, totals)
    verify(h, rows + ((0, h, -1),), tuple((w-1, d) for w, d in totals))


if __name__ == "__main__":
    tiny()
    wide()
    separated()
    nested(1027, 1, 2054)
    nested(1027, 1, 2055)
    nested(12345, 10**9, 10**15)
    print("Passed 768 random examples in both orders and all analytic checks.")
