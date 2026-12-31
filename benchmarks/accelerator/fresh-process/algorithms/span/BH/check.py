"""Differential checks for half-open integer ranges."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

MIN = -(1 << 31)
MAX = (1 << 31) - 1


def reference(values, windows):
    output = []
    for left, right in windows:
        if left == right:
            output.append((None, None, 0))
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
        output.append((low, high, total))
    return tuple(output)


def check(values, windows, expected=None):
    if expected is None:
        expected = reference(values, windows)
    got = solve(values, windows)
    assert type(got) is tuple and len(got) == len(windows)
    for window, actual, want in zip(windows, got, expected):
        assert type(actual) is tuple and len(actual) == 3
        assert all(type(a) is type(b) for a, b in zip(actual, want))
        assert actual == want, (window, actual, want)


def boundaries():
    empty = (None, None, 0)
    check((), ())
    check((), ((0, 0),) * 7, (empty,) * 7)
    check((4,), ())
    check((MIN, MAX, MAX, -9), ((2, 2), (1, 3), (0, 2), (3, 4), (4, 4)),
          (empty, (MAX, MAX, 4294967294), (MIN, MAX, -1), (-9, -9, -9), empty))
    check((MIN,) * 257, ((0, 257),) * 16384, ((MIN, MIN, MIN * 257),) * 16384)

    # All pairs, including both sides of the short-scan cutoff.
    values = tuple((i * 41) % 89 - 43 for i in range(76))
    windows = tuple((a, b) for a in range(77) for b in range(a, 77))
    check(values, windows)
    check(values[::-1], windows[::-1] + windows[::11])

    # Nonzero index origin, exact powers of two and short unaligned tails.
    values = (MIN, MAX) * 49 + tuple(range(-380, 381)) + (MAX, MIN) * 41
    windows = tuple((a, a + length) for a in (101, 111, 112, 113, 127, 128, 129)
                    for width in (32, 64, 128, 256, 512)
                    for length in (width - 1, width, width + 1))
    check(values, windows)
    check(values[::-1], windows[::2] + windows + windows[1::2])

    # Sparse work, then nearly full scans mixed with internal short requests.
    values = tuple((i * 31337) % 1009 - 504 for i in range(4097))
    check(values, ((0, 100), (3999, 4097), (1000, 1400)))
    check(values, ((0, 4097), (3, 4093), (7, 4000), (17, 49), (68, 118), (65, 199)))
    check((MAX,) * 4097, ((0, 4097), (1, 4096), (2, 4094), (0, 32), (2, 4094)))
    check(values, ((7, 300),) * 500 + ((8, 300), (7, 300)))


def density_changes():
    # Keep the indexed extent fixed as the number of distinct endpoints grows.
    # The outer extreme values must never leak across the two cut points.
    values = (MIN,) * 19 + tuple((i * 73) % 257 - 128 for i in range(257)) + (MAX,) * 31
    requests = [(19, 276), (19, 275), (20, 276)]
    requests.extend((21 + i % 48, 274 - i // 48) for i in range(48 * 36))
    for count in (3, 6, 21, 100, 257, 320, 670, 1200):
        selected = tuple(requests[:count])
        check(values, selected + selected[:5] + selected[-3:])


def differential():
    for seed in range(256):
        rng = Random(seed)
        n = rng.randint(0, 520)
        if seed % 3:
            values = tuple(rng.randint(MIN, MAX) for _ in range(n))
        else:
            values = tuple(rng.choice((MIN, MAX, -1, 0, 1)) for _ in range(n))
        windows = []
        for _ in range(rng.randrange(90)):
            left = rng.randrange(n + 1)
            mode = rng.randrange(6)
            if mode == 0 and windows:
                windows.append(rng.choice(windows))
            elif mode == 1:
                windows.append((left, min(n, left + rng.randrange(34))))
            elif mode == 2:
                windows.append((rng.randint(0, n // 3), rng.randint(2 * n // 3, n)))
            elif mode == 3:
                windows.append((left, left))
            else:
                windows.append((left, rng.randint(left, n)))
        check(values, tuple(windows))


if __name__ == "__main__":
    boundaries()
    density_changes()
    differential()
    print("Boundary checks and 256 seeded cases passed.")
