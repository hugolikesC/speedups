"""Small deterministic checks against one literal traversal per request."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def reference(values, requests):
    out = []
    for l, r in requests:
        low = high = None
        total = 0
        for i in range(l, r):
            x = values[i]
            if low is None or low > x:
                low = x
            if high is None or high < x:
                high = x
            total += x
        out.append((low, high, total))
    return tuple(out)


def check(values, requests, expected=None):
    before = tuple(list(values)), tuple(list(requests))
    result = solve(values, requests)
    if expected is None:
        expected = reference(values, requests)
    assert (values, requests) == before
    assert type(result) is tuple and len(result) == len(requests)
    for window, actual, wanted in zip(requests, result, expected):
        assert type(actual) is tuple and len(actual) == 3
        assert all(type(x) is type(y) for x, y in zip(actual, wanted))
        assert actual == wanted, (window, actual, wanted)


def boundaries():
    lo, hi = -(1 << 31), (1 << 31) - 1
    empty = (None, None, 0)
    check((), (), ())
    check((), ((0, 0),), (empty,))
    check((), ((0, 0),) * 13, (empty,) * 13)
    check((lo,), ((0, 0), (0, 1), (1, 1)), (empty, (lo, lo, lo), empty))
    values = (hi, lo, lo, 0, hi)
    check(values, ((0, 5), (1, 3), (2, 2), (3, 5), (0, 5)),
          ((lo, hi, -2), (lo, lo, -4294967296), empty, (0, hi, hi), (lo, hi, -2)))
    check((hi,) * 37, ((0, 37),) * 4096, ((hi, hi, hi * 37),) * 4096)

    # Vary the alignment of complete blocks, partial ends and excluded outliers.
    points = (0, 1, 3, 15, 16, 17, 31, 32, 33, 47, 48, 49, 63, 64, 65,
              95, 96, 127, 128, 129, 191, 192, 193, 253, 255, 256, 257)
    ranges = tuple((l, r) for l in points for r in points if l <= r)
    check(tuple(range(257)), ranges)
    check(tuple(range(256, -1, -1)), ranges[::-1])
    check((lo,) * 257, ranges)
    check((hi, lo) * 128 + (0,), ranges)
    for j in (0, 1, 15, 16, 127, 128, 255):
        values = [7] * 257
        values[j:j+2] = [hi, lo]
        check(tuple(values), ranges)
    shifted = tuple((l + 19, r + 19) for l, r in ranges)
    check(tuple(i % 23 - 11 for i in range(301)),
          ((0, 0), (1, 4)) + shifted + ((300, 301), (301, 301)))

    # A thin batch chooses larger, non-power-of-two blocks. A long ordered
    # stretch ends with an inversion, ruling out an endpoint-only answer.
    thin = tuple((i * 5, 1025 - (i * 13) % 91) for i in range(32))
    check(tuple(range(1023)) + (lo, hi), thin)
    check((lo, hi) + tuple(range(1023, 0, -1)), thin)


def randomized():
    for seed in range(240):
        rng = random.Random(seed)
        n = rng.randrange(301)
        scale = rng.choice((1, 20, 1 << 31))
        values = tuple(rng.randrange(-scale, scale) for _ in range(n))
        queries = []
        for _ in range(rng.randrange(96)):
            a = rng.randrange(n + 1)
            b = rng.randrange(n + 1)
            if seed % 3 == 0:
                b = min(n, a + rng.randrange(21))
            elif seed % 3 == 1:
                a, b = a // 3, n - b // 3
            queries.append((min(a, b), max(a, b)))
        queries.extend(queries[1::7])
        rng.shuffle(queries)
        check(values, tuple(queries))


if __name__ == "__main__":
    boundaries()
    randomized()
    print("Range summary checks passed")
