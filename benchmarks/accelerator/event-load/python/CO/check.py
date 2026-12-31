"""Run locally with python3 -IBS -bb check.py."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def direct(horizon, events):
    counts = {}
    for tick in range(horizon):
        net = sum(w for a, b, w in events if a <= tick < b)
        counts[net] = counts.get(net, 0) + 1
    return tuple(sorted(counts.items()))


def check(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(
        type(pair) is tuple and len(pair) == 2
        and type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
        for pair in result
    )
    assert result == expected, (horizon, events[:8], result[:8], expected[:8])
    assert sum(d for _, d in result) == horizon
    assert sum(v * d for v, d in result) == sum((b - a) * w for a, b, w in events)


def tiny_cases():
    cases = (
        (0, ()),
        (0, ((0, 0, -1),)),
        (1, ()),
        (8, ((1, 5, 3), (4, 7, -4))),
        (12, ((0, 4, 5), (4, 12, 5), (7, 7, -2))),
        (17, ((1, 16, -2), (1, 16, 2), (4, 6, -2), (4, 6, -2))),
        (20, ((4, 15, 2), (9, 12, -2), (0, 20, -1), (6, 15, 0))),
        (28, ((0, 3, 11), (5, 8, -11), (8, 10, 22), (14, 18, 11), (18, 28, -11))),
    )
    for h, events in cases:
        check(h, events, direct(h, events))

    # Exhaust all 900 ordered pairs on three ticks. With two effective
    # events even the distinct nonzero loads share the idle slot.
    triples = tuple((a, b, w) for a in range(4) for b in range(a, 4)
                    for w in (-5, 0, 5))
    for left in triples:
        for right in triples:
            events = (left, right)
            check(3, events, direct(3, events))

    rng = Random(784317)
    for trial in range(750):
        h = rng.randrange(25)
        data = []
        for _ in range(rng.randrange(23)):
            a = rng.randrange(h + 1)
            b = rng.randrange(a, h + 1)
            w = rng.choice((-1000000, -7, -1, 0, 1, 7, 1000000, rng.randrange(-30, 31)))
            data.append((a, b, w))
            if rng.randrange(6) == 0:
                data.append((a, b, w if trial % 2 else -w))
        rng.shuffle(data)
        events = tuple(data)
        expected = direct(h, events)
        check(h, events, expected)

        # Stretch the same discrete timeline and add unequal idle margins.
        # The original tick counts give exact answers even for huge gaps.
        if h and trial % 19 == 0:
            big = 10**15
            scale = (big - 17) // h
            shifted = tuple((5 + a * scale, 5 + b * scale, w)
                            for a, b, w in reversed(events))
            totals = {level: duration * scale for level, duration in expected}
            totals[0] = totals.get(0, 0) + big - h * scale
            check(big, shifted, tuple(sorted(totals.items())))


def long_cases():
    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((0, h, 1000000),), ((1000000, h),))
    check(h, ((9, h - 9, -1000000),), ((-1000000, h - 18), (0, 18)))
    check(h, ((h - 11, h, 8), (0, 3, -3), (1000, 1000, 9)),
          ((-3, 3), (0, h - 14), (8, 11)))
    check(h, ((h // 2, h, -6), (0, h // 2, 4), (h // 2, h, 10)), ((4, h),))
    check(h, ((3, h - 7, 11), (17, h - 23, -20), (47, h - 53, 9)),
          ((-9, 60), (0, h - 90), (11, 30)))
    check(h, ((1, h - 1, 7), (1, h - 1, -7), (0, h, 0), (h, h, -5)), ((0, h),))
    check(h, ((h, h, -1), (0, h, 0)), ((0, h),))

    # Each concentric shell has two equal sides. The innermost level
    # includes the entire central gap and exceeds a signed 32-bit load.
    n = 10001
    step = 1000000007
    events = tuple((i * step, h - i * step, 1000000) for i in range(n))
    shells = tuple((j * 1000000, 2 * step) for j in range(1, n))
    check(h, events, shells + ((n * 1000000, h - 2 * (n - 1) * step),))

    # All loads, including idle, map to one slot. The intervals are
    # disjoint, so their individual lengths determine the answer.
    n = 10003
    stride = h // (n + 1)
    expected = {0: h}
    data = []
    for i in range(n):
        a = (i + 1) * stride
        length = 1 + (i * 123456789) % (stride - 1)
        w = (2 * n + 1) * (1 + i % 19) * (-1 if i % 2 else 1)
        data.append((a, a + length, w))
        expected[0] -= length
        expected[w] = expected.get(w, 0) + length
    Random(68333).shuffle(data)
    check(h, tuple(data), tuple(sorted(expected.items())))


if __name__ == "__main__":
    tiny_cases()
    long_cases()
    print("OK including 900 ordered pairs, 750 random tiny batches and two large analytic batches")
