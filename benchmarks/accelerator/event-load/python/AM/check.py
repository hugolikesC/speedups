"""Compare the sweep with literal tick loads and analytic large cases."""

import sys
from itertools import accumulate, groupby
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(horizon, events):
    ticks = sorted(sum(w for a, b, w in events if a <= t < b)
                   for t in range(horizon))
    return tuple((k, len(list(g))) for k, g in groupby(ticks))


def check(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 for pair in result)
    assert all(type(k) is int and type(d) is int and d > 0 for k, d in result)
    assert sum(d for _, d in result) == horizon
    assert all(p[0] < q[0] for p, q in zip(result, result[1:]))
    assert result == expected


def small_cases():
    check(0, ((0, 0, -1),), ())
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(7, ((1, 3, 4), (3, 5, 4), (3, 3, 9), (0, 7, 0)), ((0, 3), (4, 4)))
    check(1, ((0, 1, -1), (0, 1, 1)), ((0, 1),))
    rng = Random(19033)
    for i in range(720):
        horizon = rng.randrange(48)
        count = rng.randrange(1, 10) if i % 2 else rng.randrange(12, 26)
        rows = []
        for _ in range(count):
            if rows and rng.randrange(5) == 0:
                a, b, w = rng.choice(rows)
                w *= rng.choice((-1, 1))
            else:
                a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
                w = rng.choice((-1000000, -2, -1, 0, 1, 1000000, rng.randrange(-40, 41)))
            rows.append((a, b, w))
        events = tuple(rows)
        expected = literal(horizon, events)
        check(horizon, events, expected)
        check(horizon, events[::-1], expected)


def long_cases():
    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((1, h - 1, 1000000), (h // 2, h, -1000000)),
          ((-1000000, 1), (0, h // 2), (1000000, h // 2 - 1)))
    check(h, ((1, h - 1, 45), (1, h - 1, -45), (h - 1, h, -2),
              (0, 1, -1), (h, h, 1000000)), ((-2, 1), (-1, 1), (0, h - 2)))
    check(h, ((5, h - 5, 4), (0, h, -3), (3, h - 3, -7), (1, h - 1, 6)),
          ((-4, 4), (-3, 2), (0, h - 10), (3, 4)))
    check(h, ((h - 1, h, -1000000), (0, h - 1, 1000000), (0, h, 7)),
          ((-999993, 1), (1000007, h - 1)))
    check(h, ((0, h, -17), (1, h - 1, 12), (1, h - 1, -12)), ((-17, h),))


def many_levels():
    # Each prefix of weights is active for two equal strips. The innermost
    # prefix occupies one continuous strip of twice the width.
    n = 10007
    for width, sign in ((1, 1), (10**10, -1)):
        weights = [sign * 65536 * (1 + i % 15) for i in range(n)]
        events = tuple((i * width, (2 * n - i) * width, w)
                       for i, w in enumerate(weights))
        expected = tuple(sorted((load, 2 * width) for load in accumulate(weights)))
        check(2 * n * width, events[::2] + events[1::2][::-1], expected)


if __name__ == "__main__":
    small_cases()
    long_cases()
    many_levels()
