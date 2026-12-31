"""Independent range scans, edge cases and seeded differentials."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1
EMPTY = (None, None, 0)


def reference(values, requests):
    result = []
    for left, right in requests:
        window = values[left:right]
        result.append((min(window, default=None), max(window, default=None), sum(window)))
    return tuple(result)


def check(values, requests, expected=None):
    if expected is None:
        expected = reference(values, requests)
    actual = solve(values, requests)
    assert type(actual) is tuple and len(actual) == len(requests) == len(expected)
    for request, row, want in zip(requests, actual, expected):
        assert type(row) is tuple and len(row) == 3
        assert all(type(a) is type(b) for a, b in zip(row, want))
        assert row == want, (len(values), request, row, want)


def boundaries():
    check((), (), ())
    check((), ((0, 0),) * 3, (EMPTY,) * 3)
    check((-8,), ((0, 1),), ((-8, -8, -8),))
    check((HIGH, HIGH, LOW, 0, -7, LOW),
          ((0, 0), (0, 2), (0, 6), (2, 3), (2, 6), (4, 6), (3, 4), (6, 6)),
          (EMPTY, (HIGH, HIGH, 4294967294), (LOW, HIGH, -9), (LOW, LOW, LOW),
           (LOW, 0, -4294967303), (LOW, -7, -2147483655), (0, 0, 0), EMPTY))
    check((LOW,) * 101, ((0, 101),) * 8192, ((LOW, LOW, LOW * 101),) * 8192)

    # Exhaust start and end positions with excluded outer extremes.
    for n in (17, 31, 48, 65):
        values = (LOW,) + tuple((i * 19) % 47 - 23 for i in range(n)) + (HIGH,)
        ranges = tuple((l, r) for l in range(1, n + 2) for r in range(l, n + 2))
        check(values, ranges)
        check(values[::-1], ranges[::-1] + ranges[::7])

    data = tuple(range(64))
    halves = ((0, 64), (0, 32), (32, 64))
    check(data, halves)
    check(data, halves + ((1, 18),))
    check(data, ((0, 64), (63, 64), (1, 18), (0, 0)) * 513)

    # Irregular aligned leaves, with adjacent cuts and an offset.
    values = tuple(HIGH if i % 3 else LOW for i in range(2061))
    wide = ((3, 2059), (4, 2058), (7, 2057), (70, 87), (2037, 2058))
    check(values, wide + wide[::-1])

    # More cuts than leaves, an incomplete tail and a window inside one leaf.
    dense = tuple((3 + 3 * i, 2059 - 7 * i) for i in range(80))
    offsets = ((5, 22), (3, 27), (27, 51), (2040, 2059), (25, 201))
    data = tuple((i * 97) % 1169 - 730 for i in range(2061))
    check(data, dense + offsets)
    check(data[::-1], offsets + dense[::-1] + offsets)


def differential(seed):
    rng = Random(seed)
    n = rng.randrange(258)
    if seed % 4 == 0:
        values = tuple(rng.choice((LOW, HIGH, 0, -1, 1)) for _ in range(n))
    else:
        values = tuple(rng.randint(LOW, HIGH) for _ in range(n))
    requests = []
    for _ in range(rng.randrange(100)):
        if requests and rng.randrange(5) == 0:
            requests.append(rng.choice(requests))
        else:
            x, y = rng.randrange(n + 1), rng.randrange(n + 1)
            requests.append((min(x, y), max(x, y)))
    check(values, tuple(requests))


if __name__ == "__main__":
    boundaries()
    for seed in range(240):
        differential(seed)
    print("Boundary cases and 240 seeded differential cases passed.")
