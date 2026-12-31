"""Deterministic differential checks for half-open count and weight queries."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


MIN = -(1 << 31)
MAX = (1 << 31) - 1


def reference(rows, requests):
    out = []
    for start, stop, lower, upper in requests:
        weights = [w for key, w in rows[start:stop] if lower <= key < upper]
        out.append((len(weights), sum(weights)))
    return tuple(out)


def check(rows, requests):
    actual = solve(rows, requests)
    assert type(actual) is tuple and len(actual) == len(requests)
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
    expected = reference(rows, requests)
    assert actual == expected, (rows, requests, expected, actual)
    return actual


def edges():
    check((), ())
    check((), ((0, 0, MIN, MAX), (0, 0, MAX, MIN)))
    rows = ((MIN, MIN), (2, 7), (2, -9), (-3, 5), (MAX, MAX), (2, MAX))
    queries = ((0, 6, MIN, MAX), (1, 3, 2, 3), (2, 6, -3, 2),
               (0, 1, MIN, MIN + 1), (4, 5, MIN, MAX), (2, 2, MIN, MAX),
               (0, 6, 5, -3), (0, 6, 2, 2))
    assert check(rows, queries) == ((5, 2), (2, -2), (1, 5), (1, MIN),
                                    (0, 0), (0, 0), (0, 0), (0, 0))
    check(rows, ())
    check(((0, MAX),), ((0, 1, -1, 1),) * 4096)
    check(rows, ((0, len(rows), MAX, MIN),) * 111)
    check(rows, queries[::-1] + queries * 3)


def indexed_cases():
    # The first and last rows are outside every long window.
    for kinds in (1, 2, 3, 8, 23, 24, 25, 41):
        n = 127
        data = tuple((i % kinds, (MIN, MAX, 0, -1)[i % 4]) for i in range(n))
        rows = ((MIN, MAX),) + data + ((MAX, MIN),)
        cuts = [(1, n + 1, i, i + 1) for i in range(kinds)]
        cuts.extend((1 + i, n + 1 - i, 0, kinds) for i in range(14))
        cuts.extend((2, n - i, i % kinds, kinds) for i in range(20))
        cuts.extend(((0, 1, MIN, 0), (7, 7, 0, kinds), (1, n + 1, -10, -1)))
        check(rows, tuple(cuts[::-1] + cuts[:7]))

    # Exercise the signed extremes on both sides of changes in digit width.
    for n in (31, 32, 33, 63, 64, 65, 127, 128):
        queries = tuple((i, n, lo, hi) for i in range(9)
                        for lo, hi in ((MIN, 0), (0, MAX), (MIN, MAX)))
        for w in (MIN, MAX):
            rows = ((-1, w),) * (n - 1) + ((2, w),)
            check(rows, queries)

    # Many different row keys but only a few relevant threshold intervals.
    rows = tuple((i - 64, i * 17 - 500) for i in range(128))
    check(rows, tuple((i, i + 90, lo, hi) for i in range(25)
                      for lo, hi in ((-33, -1), (-1, 20), (-33, 20))))
    check(rows, tuple((i, i + 90, -4, 11) for i in range(25)))
    check(rows, tuple((0, 128, 100 + i, 101 + i) for i in range(20)))

    # A maximum key cannot satisfy a strict upper bound of MAX.
    endpoints = (MIN, MIN + 1, -2, -1, 0, 1, MAX - 1, MAX)
    rows = tuple((key, key) for key in endpoints) * 9
    check(rows, tuple((1, 71, lo, hi) for lo in endpoints for hi in endpoints))


def seeded():
    for seed in range(240):
        rng = random.Random(seed)
        n = rng.randrange(121)
        span = rng.choice((1, 3, 7, 25, 50, 200))
        rows = tuple((rng.randrange(span) - span // 2,
                      rng.choice((MIN, MAX, 0, rng.randint(MIN, MAX))))
                     for _ in range(n))
        queries = []
        for _ in range(rng.randrange(101)):
            if queries and rng.randrange(6) == 0:
                queries.append(rng.choice(queries))
                continue
            if rng.randrange(2):
                start = rng.randrange(n // 4 + 1)
                stop = n - rng.randrange(n // 4 + 1)
            else:
                start = rng.randrange(n + 1)
                stop = rng.randrange(start, n + 1)
            lower = rng.randrange(-span, span + 1)
            upper = rng.randrange(-span, span + 1)
            if rng.randrange(3):
                lower, upper = sorted((lower, upper))
            queries.append((start, stop, lower, upper))
        check(rows, tuple(queries))


if __name__ == "__main__":
    edges()
    indexed_cases()
    seeded()
    print("Boundary checks and 240 seeded cases passed")
