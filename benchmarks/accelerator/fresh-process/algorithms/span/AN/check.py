"""Small deterministic checks against an independent, position-by-position scan."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def reference(values, left, right):
    low = high = None
    total = 0
    for pos in range(left, right):
        x = values[pos]
        if low is None or x < low:
            low = x
        if high is None or x > high:
            high = x
        total += x
    return low, high, total


def check(values, requests):
    got = solve(values, requests)
    assert type(got) is tuple and len(got) == len(requests)
    for key, answer in zip(requests, got):
        expected = reference(values, *key)
        assert type(answer) is tuple and len(answer) == 3
        assert all(type(x) is type(y) for x, y in zip(answer, expected))
        assert answer == expected, (key, answer, expected)


def boundaries():
    check((), ())
    check((), ((0, 0),) * 3)
    check((LOW,), ())
    check((HIGH,), ((0, 1),))
    check((LOW,), ((1, 1), (0, 1), (0, 0), (0, 1)))
    values = (5, -7, 5, 0, HIGH, LOW)
    requests = ((0, 6), (6, 6), (1, 2), (0, 3), (4, 6), (0, 6))
    assert solve(values, requests) == (
        (LOW, HIGH, 2), (None, None, 0), (-7, -7, -7),
        (-7, 5, 3), (LOW, HIGH, -1), (LOW, HIGH, 2),
    )
    check(values, requests)
    assert solve((LOW,) * 97, ((1, 97),) * 4096) == ((LOW, LOW, 96 * LOW),) * 4096
    check(tuple(range(222)), ((7, 40), (120, 220), (2, 2), (7, 40)))

    # Exercise the dense one-element blocks and every kind of empty interval.
    check(tuple(i % 7 - 3 for i in range(65)),
          tuple((a, b) for b in range(65, -1, -1) for a in range(b + 1)))

    # Monotone runs after extremes outside most windows force long parent paths.
    ranges = tuple((a, b) for b in (257, 193, 256, 247, 131)
                   for a in (17, 8, 53, 24, 1, 0, 7, 30, 2, 64))
    for tail in (tuple(range(255)), tuple(range(254, -1, -1)), (HIGH,) * 255,
                 (LOW,) * 255, tuple((2, 2, -5, -5)[i % 4] for i in range(255))):
        values = (LOW, HIGH) + tail
        check(values, ranges + ranges[::3])
        shifted = tuple((a + 11, b + 11) for a, b in reversed(ranges))
        check((7,) * 11 + values + (8,) * 9, shifted)

    # A short interior-free window among large overlapping intervals.
    check(tuple(range(521)), ((0, 521), (8, 41), (1, 520), (2, 519)))


def differential():
    for seed in range(256):
        rng = random.Random(seed)
        n = rng.randrange(181)
        if seed % 2:
            values = tuple(rng.randint(LOW, HIGH) for _ in range(n))
        else:
            values = tuple(rng.choice((LOW, -1, 0, 1, HIGH)) for _ in range(n))
        requests = []
        for i in range(rng.randrange(1, 65)):
            if i % 5 == 0:
                key = rng.randrange(n // 3 + 1), n - rng.randrange(n // 3 + 1)
            elif i % 5 == 1:
                key = rng.choice(requests)
            else:
                x, y = rng.randrange(n + 1), rng.randrange(n + 1)
                key = min(x, y), max(x, y)
            requests.append(key)
        rng.shuffle(requests)
        check(values, tuple(requests))


if __name__ == "__main__":
    boundaries()
    differential()
    print("Boundary checks and 256 seeded batches passed.")
