"""Small deterministic checks against an independent range filter."""

import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


MIN = -(1 << 31)
MAX = (1 << 31) - 1


def reference(rows, requests):
    answers = []
    for start, stop, low, high in requests:
        weights = [rows[i][1] for i in range(start, stop)
                   if low <= rows[i][0] < high]
        answers.append((len(weights), sum(weights)))
    return tuple(answers)


def check(rows, requests, expected=None):
    actual = solve(rows, requests)
    assert type(actual) is tuple and len(actual) == len(requests)
    assert all(type(pair) is tuple and len(pair) == 2
               and type(pair[0]) is int and type(pair[1]) is int for pair in actual)
    assert actual == reference(rows, requests), (rows, requests, actual)
    if expected is not None:
        assert actual == expected


def edges():
    check((), (), ())
    check((), ((0, 0, MIN, MAX),), ((0, 0),))
    check(((0, -1),), ())
    rows = ((MIN, MIN), (3, MAX), (3, -6), (-1, 9), (MAX, 14), (0, -4))
    queries = ((0, 6, MIN, MAX), (1, 4, 3, 4), (2, 3, 3, 4), (3, 3, 0, 5),
               (0, 6, 4, 3), (0, 6, 3, 3), (0, 6, MIN, MIN + 1),
               (5, 6, 0, 1), (4, 5, MIN, MAX), (0, 6, MIN, MAX))
    check(rows, queries, ((5, -2), (2, MAX - 6), (1, -6), (0, 0), (0, 0),
                          (0, 0), (1, MIN), (1, -4), (0, 0), (5, -2)))
    check(rows, queries[3:6])
    check(rows, ((0, 6, MAX, MIN),) * 42)
    check(rows, ((2, 3, 3, 4),) * 8193, ((1, -6),) * 8193)


def sweeps():
    rows = tuple((i - 64, MIN if i % 4 else MAX) for i in range(128))
    # Two thresholds, many different windows and a full power-of-two count.
    dense = tuple((i, 128 - j, MIN, MAX) for i in range(14) for j in range(14))
    check(rows, dense)
    check(((0, MAX),) * 128, dense[::-1])
    # Many thresholds and two disconnected groups of positional intervals.
    sparse = tuple((base + i % 17, base + 54 - i % 13, i - 99, i - 23)
                   for i in range(180) for base in (2, 71))
    check(rows, sparse[::-1] + sparse[::7] + ((1, 2, 8, 8),))
    check(rows, sparse + dense[:2])
    check(((0, MIN),) * 128, sparse + dense[:2])
    check(((MAX, 7),) * 128, sparse)
    check(rows, tuple((0, 128, -80 + i, 80 + i) for i in range(125)))

    # A sweep with distinct keys at every cell and nearby as well as distant ends.
    shuffle = tuple(((23 * i) % 63 - 32, 17 - i) for i in range(63))
    windows = tuple((a, b, a - 32, b - 32) for a in range(63)
                    for b in range(a + 1, 64) if b - a == 1 or b - a >= 16)
    check(shuffle, windows[::-1])


def randomized():
    extremes = (MIN, MIN + 1, -1, 0, 1, MAX - 1, MAX)
    for seed in range(240):
        rng = Random(seed)
        n = rng.randrange(91)
        rows = tuple((rng.choice(extremes) if i % 3 else rng.randint(-35, 35),
                      rng.choice(extremes) if i % 2 else rng.randint(MIN, MAX))
                     for i in range(n))
        requests = []
        for i in range(rng.randrange(105)):
            if requests and i % 7 == 0:
                requests.append(rng.choice(requests))
                continue
            if seed % 3 == 0:
                left = rng.randrange(n // 4 + 1)
                right = n - rng.randrange(n // 4 + 1)
                low, high = rng.randint(-50, 0), rng.randint(1, 50)
            else:
                left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                low, high = rng.choice(extremes), rng.choice(extremes)
            requests.append((left, right, low, high))
        check(rows, tuple(requests))


if __name__ == "__main__":
    edges()
    sweeps()
    randomized()
    print("OK - exact pairs, boundary cases, both sweep paths and 240 seeded cases")
