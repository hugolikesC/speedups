"""Deterministic checks against one independent traversal per request."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


MINIMUM = -(1 << 31)
MAXIMUM = (1 << 31) - 1


def reference(values, requests):
    result = []
    for left, right in requests:
        if left == right:
            result.append((None, None, 0))
            continue
        low = high = values[left]
        total = 0
        for i in range(left, right):
            x = values[i]
            if x < low:
                low = x
            if x > high:
                high = x
            total += x
        result.append((low, high, total))
    return tuple(result)


def check(values, requests, expected=None):
    if expected is None:
        expected = reference(values, requests)
    actual = solve(values, requests)
    assert type(actual) is tuple and len(actual) == len(requests) == len(expected)
    for request, answer, wanted in zip(requests, actual, expected):
        assert type(answer) is tuple and len(answer) == 3
        assert all(type(x) is type(y) for x, y in zip(answer, wanted))
        assert answer == wanted, (values, request, answer, wanted)


def boundaries():
    check((), ())
    check((), ((0, 0),))
    check((7,), ((0, 0), (1, 1), (0, 1), (0, 1)))
    values = (MAXIMUM, MAXIMUM, MINIMUM, MINIMUM, 0, 7)
    pairs = ((0, 2), (2, 4), (0, 5), (4, 4), (0, 1), (0, 6), (6, 6))
    expected = ((MAXIMUM, MAXIMUM, 4294967294), (MINIMUM, MINIMUM, -4294967296),
                (MINIMUM, MAXIMUM, -2), (None, None, 0), (MAXIMUM,) * 3,
                (MINIMUM, MAXIMUM, 5), (None, None, 0))
    check(values, pairs, expected)
    check(values, pairs * 1000, expected * 1000)
    check(values, ((0, 5),) * 16384, ((MINIMUM, MAXIMUM, -2),) * 16384)

    # Check every pair, including exact block edges and short residual ranges.
    values = (MINIMUM, 1, 3, MAXIMUM, 0, -5, 3) * 13
    check(values, tuple((l, r) for r in range(92) for l in range(r + 1)))
    for n in (95, 257, 520, 1079):
        values = tuple(range(-n, 0))
        nested = tuple((5 + j, n - 1 - j) for j in range(6))
        check(values, nested + ((5, 38), (0, 32), (n, n)))

    values = (3, -9, 3, 1, 1, MAXIMUM, 6, MINIMUM) * 32
    check(values, ((0, 82), (34, 101)))
    check(values, ((0, 83), (34, 101)))
    check(values, ((0, 45), (1, 44), (2, 43), (3, 42), (180, 220)))
    check(values, ((3, 101), (11, 189), (86, 220), (175, 256)))
    gaps = tuple((base + i, base + i + 49) for base in (0, 110) for i in range(42))
    check(values, gaps[::-1] + gaps[::5])
    tied = tuple((i, 85) for i in range(42)) + tuple((43, i) for i in range(85, 139))
    check(values, tied)
    for widths in ((60, 42), (75, 60, 42), (88, 75, 60, 42)):
        check(values, tuple((i, i + w) for i in range(48) for w in widths))


def seeded():
    for seed in range(300):
        rng = Random(seed)
        shape = seed % 6
        n = rng.randint(0 if shape == 0 else 80, 270)
        palette = (MINIMUM, -1, 0, 1, MAXIMUM)
        if seed % 5 == 0:
            values = (rng.choice(palette),) * n
        elif seed % 5 == 1:
            values = tuple(rng.choice(palette) for _ in range(n))
        else:
            values = tuple(rng.randint(MINIMUM, MAXIMUM) for _ in range(n))
        m = rng.randint(10, 70)
        if shape == 0:
            ranges = [tuple(sorted((rng.randrange(n + 1), rng.randrange(n + 1)))) for _ in range(m)]
        elif shape == 1:
            width = rng.randint(33, n)
            ranges = [(i, i + width) for i in range(0, n - width + 1, rng.randint(1, 5))]
        elif shape == 2:
            ranges = [(i, n - i) for i in range(min(m, n // 2))]
        elif shape == 3:
            ranges = [(rng.randint(0, n // 4), rng.randint(3 * n // 4, n)) for _ in range(m)]
        else:
            starts = sorted(rng.randint(0, n // 3) for _ in range(m))
            ends = sorted(rng.randint(2 * n // 3, n) for _ in range(m))
            ranges = list(zip(starts, ends))
            if shape == 5:
                ranges.extend((i, n // 2 + i) for i in range(n // 4))
        ranges.extend(ranges[::3])
        ranges.extend(((0, 0), (n, n)))
        rng.shuffle(ranges)
        check(values, tuple(ranges))


if __name__ == '__main__':
    boundaries()
    seeded()
    print('Boundary checks and 300 seeded cases passed.')
