"""Local correctness checks for the load duration solver."""

import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def direct(horizon, events):
    """Deliberately inspect every tick on very short timelines."""
    totals = {}
    for tick in range(horizon):
        level = sum(load for a, b, load in events if a <= tick < b)
        totals[level] = totals.get(level, 0) + 1
    return tuple(sorted(totals.items()))


def check(horizon, events, expected=None):
    if expected is None:
        expected = direct(horizon, events)
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(
        type(row) is tuple and len(row) == 2 and
        type(row[0]) is int and type(row[1]) is int and row[1] > 0
        for row in result
    )
    assert sum(duration for _, duration in result) == horizon
    assert result == expected, (horizon, events[:8], result[:8], expected[:8])


def small_cases():
    check(0, ())
    check(0, ((0, 0, -14), (0, 0, 8)))
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(7, ((0, 7, -5),))
    check(8, ((1, 7, -5),))
    check(8, ((1, 7, 5),))
    check(9, ((1, 3, 8), (3, 5, 8), (3, 3, 6), (5, 9, -8)))
    check(12, ((1, 7, 9), (3, 3, -1), (3, 12, 0), (7, 12, 8), (11, 11, -5)))
    check(12, ((1, 7, 9), (3, 3, -1), (3, 12, 0), (6, 12, 8), (11, 11, -5)))
    check(11, ((8, 9, 0), (2, 4, -7), (2, 4, 7), (4, 10, -3), (4, 10, 3)))
    check(20, ((12, 19, -2), (1, 3, 1), (5, 8, 2), (10, 16, 2), (12, 12, -9)))
    rng = Random(291)
    for trial in range(1000):
        horizon = rng.randrange(25)
        rows = []
        for _ in range(rng.randrange(32)):
            if rows and rng.randrange(4) == 0:
                a, b, load = rng.choice(rows)
                if rng.randrange(2):
                    load = -load
            else:
                a = rng.randrange(horizon + 1)
                b = rng.randrange(a, horizon + 1)
                load = rng.choice((-1000000, -2, -1, 0, 1, 2, 1000000, rng.randrange(-50, 51)))
            rows.append((a, b, load))
        if trial % 3 == 0:
            rows.sort()
        elif trial % 3 == 1:
            rows.sort(reverse=True)
        check(horizon, tuple(rows))


def long_timelines():
    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((0, h, 1000000), (0, h, -1000000), (h, h, 7)), ((0, h),))
    check(h, ((h - 1, h, 3), (0, 1, -2)), ((-2, 1), (0, h - 2), (3, 1)))
    check(h, ((h // 2, h, 4), (0, h // 2, -9)), ((-9, h // 2), (4, h // 2)))
    check(h, ((0, h, 12), (11, h - 11, -15), (11, h - 11, 2)),
          ((-1, h - 22), (12, 22)))
    check(h, ((h - 10, h - 5, 7), (5, 8, -3), (h - 7, h, -4)),
          ((-4, 5), (-3, 3), (0, h - 13), (3, 2), (7, 3)))


def large_batches():
    # Many shared boundaries and signed loads, still small enough to count ticks.
    rng = Random(921)
    rows = []
    for i in range(12000):
        a = rng.randrange(18)
        b = rng.randrange(a, 18)
        rows.append((a, b, rng.randrange(-1000000, 1000001)))
    check(17, tuple(rows))

    # Every depth occurs for two ticks. Repeated levels cross batch boundaries.
    n = 5003
    nested = tuple((i, 2 * n - i, 1000000) for i in range(n))
    check(2 * n, nested, tuple((i * 1000000, 2) for i in range(1, n + 1)))

    # Two disjoint runs with identical low bits in every load and no idle time.
    n = 4096
    separated = tuple((i, i + 1, -128 * (i % n + 1)) for i in reversed(range(2 * n)))
    check(2 * n, separated, tuple((-128 * i, 2) for i in range(n, 0, -1)))

    # A direct prefix fills a batch. The overlapping suffix revisits
    # load one, cancels in the middle and leaves two gaps overall.
    unit = 1 << 36
    prefix = tuple((i * unit, (i + 1) * unit, i) for i in range(1, n + 1))
    x = (n + 1) * unit
    suffix = ((x + unit, x + 2 * unit, -1), (x, x + 3 * unit, 1))
    expected = ((0, 3 * unit), (1, 3 * unit)) + tuple((i, unit) for i in range(2, n + 1))
    check(x + 4 * unit, prefix + suffix, expected)


if __name__ == "__main__":
    small_cases()
    long_timelines()
    large_batches()
    print("All load duration checks passed.")
