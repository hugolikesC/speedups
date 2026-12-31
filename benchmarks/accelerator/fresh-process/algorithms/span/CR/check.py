"""Small deterministic differential tests for the range summaries."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


LOW, HIGH = -(1 << 31), (1 << 31) - 1


def reference(values, requests):
    result = []
    for left, right in requests:
        low = high = None
        total = 0
        for i in range(left, right):
            x = values[i]
            if low is None or x < low:
                low = x
            if high is None or x > high:
                high = x
            total += x
        result.append((low, high, total))
    return tuple(result)


def check(values, requests):
    expected = reference(values, requests)
    actual = solve(values, requests)
    assert type(actual) is tuple and len(actual) == len(requests)
    for request, got, want in zip(requests, actual, expected):
        assert type(got) is tuple and len(got) == 3
        assert all(type(x) is type(y) for x, y in zip(got, want))
        assert got == want, (values, request, got, want)


def boundaries():
    check((), ())
    check((), ((0, 0),) * 4)
    check((LOW,), ((0, 1),))
    check((HIGH, LOW), ((1, 1), (0, 2), (0, 1), (1, 2), (2, 2)))
    check((HIGH,) * 131, ((0, 131), (2, 100), (3, 131), (100, 131)))
    check((LOW,) * 131, ((0, 131), (0, 100), (3, 131), (100, 131)))
    values = tuple(range(-38, 38))
    every = tuple((l, r) for r in range(77) for l in range(r + 1))
    check(values, every)
    check(values[::-1], every[::-1])
    check((LOW, HIGH, 0, -1) * 19, every)
    # A gap containing both extremes, then a boundary with simultaneous events.
    values = tuple(range(80)) + (LOW, HIGH) + tuple(range(-180, 0))
    windows = ((82, 130), (0, 80), (0, 45), (9, 80), (130, 262),
               (82, 176), (130, 201), (176, 262), (176, 210), (40, 40))
    check(values, windows + windows[::-1])
    check(values, ((82, 120),) * 4096)
    check(values, ((1, 34), (2, 35), (1, 34), (80, 80)) * 512)
    # Overlap on both sides of isolated requests sharing boundary points.
    check(values, ((0, 39), (0, 50), (50, 88), (88, 123), (127, 170),
                   (170, 247), (172, 262), (201, 247), (236, 236)))
    for sequence in (values, values[::-1]):
        check(sequence, tuple((5, r) for r in range(43, 263)))
        check(sequence, tuple((l, 262) for l in range(215, -1, -1)))


def differential():
    for seed in range(300):
        rng = random.Random(seed)
        n = rng.randrange(201)
        values = tuple(rng.choice((LOW, HIGH, 0, -1, 1)) if seed % 2
                       else rng.randint(LOW, HIGH) for _ in range(n))
        if seed % 5 == 0:
            values = tuple(sorted(values, reverse=bool(seed % 2)))
        requests = []
        for _ in range(rng.randrange(100)):
            a, b = rng.randrange(n + 1), rng.randrange(n + 1)
            mode = rng.randrange(7)
            if mode == 0 and requests:
                requests.append(rng.choice(requests))
            elif mode == 1:
                requests.append((0, b))
            elif mode == 2:
                requests.append((a, n))
            elif mode == 3:
                requests.append((a, min(n, a + rng.choice((0, 1, 2, 31, 32, 33)))))
            else:
                requests.append((a, b) if a <= b else (b, a))
        rng.shuffle(requests)
        check(values, tuple(requests))


if __name__ == '__main__':
    boundaries()
    differential()
    print('Boundary checks and 300 seeded comparisons passed.')
