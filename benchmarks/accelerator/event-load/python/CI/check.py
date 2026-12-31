"""Independent small checks and large-time identities for the load sweep."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def direct(horizon, events):
    # Evaluate the definition independently at each tick of a tiny job.
    histogram = {}
    for tick in range(horizon):
        load = sum(w for a, b, w in events if a <= tick < b)
        histogram[load] = histogram.get(load, 0) + 1
    return tuple(sorted(histogram.items()))


def verify(horizon, events, expected=None):
    if expected is None:
        expected = direct(horizon, events)
    got = solve(horizon, events)
    assert type(got) is tuple
    assert all(type(p) is tuple and len(p) == 2 and
               type(p[0]) is int and type(p[1]) is int and p[1] > 0
               for p in got)
    assert all(x[0] < y[0] for x, y in zip(got, got[1:]))
    assert sum(length for _, length in got) == horizon
    assert got == expected, (horizon, events[:8], got[:8], expected[:8])
    return got


def fixed_cases():
    verify(0, ())
    verify(0, ((0, 0, -1), (0, 0, 1)))
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(8, ((6, 8, 0), (1, 1, -9)))
    verify(5, ((0, 2, 7), (2, 5, 7), (0, 2, -7), (2, 5, -7)))
    verify(6, ((0, 3, 1), (3, 6, -1)))
    verify(7, ((0, 3, 1), (3, 7, -1)))
    verify(12, ((1, 3, -9), (3, 6, 9), (6, 8, 18), (9, 10, -9)))
    # Idle and every occupied level compete for the very same slot.
    verify(641, tuple((2*i + 1, 2*i + 2, 257 * ((i % 31 - 15) or 1))
                      for i in reversed(range(128))))

    h = 10**15
    verify(h, (), ((0, h),))
    verify(h, ((1, h, -1_000_000),), ((-1_000_000, h - 1), (0, 1)))
    verify(h, ((0, h, 1_000_000),), ((1_000_000, h),))
    verify(h, ((0, h, -12), (0, h, 7), (h, h, 99)), ((-5, h),))
    verify(h, ((0, h, 3), (1, h, -6)), ((-3, h - 1), (3, 1)))
    verify(h, ((15, h - 15, 5), (0, h, 4), (7, h - 7, -9)),
           ((-5, 16), (0, h - 30), (4, 14)))
    cut = h // 2
    verify(h, ((cut, h, 2), (cut, cut, -94), (0, cut, 2), (cut - 2, cut + 3, -7)),
           ((-5, 5), (2, h - 5)))
    verify(h, ((1, h - 1, -600000), (1, h - 1, 600000), (0, h, 0)), ((0, h),))
    verify(h, ((0, h, -1_000_000),) * 3 + ((1, h - 1, 1_000_000),),
           ((-3_000_000, 2), (-2_000_000, h - 2)))
    # Four intervals give nine slots. The zero level owns slot zero,
    # forcing several signed collisions and a repeated displaced key.
    verify(h, ((1, 4, 9), (4, 7, -9), (9, 11, 9), (11, 14, 18)),
           ((-9, 3), (0, h - 11), (9, 5), (18, 3)))


def generated_cases():
    tiny = tuple((a, b, w) for a in range(3) for b in range(a, 3)
                 for w in (-1, 0, 1))
    for pair in product(tiny, repeat=2):
        verify(2, pair)

    rng = Random(128336)
    for i in range(800):
        h = rng.randrange(65)
        n = rng.randrange(26)
        batch = []
        for _ in range(n):
            if batch and rng.randrange(5) == 0:
                a, b, w = rng.choice(batch)
                if rng.randrange(2):
                    w = -w
            else:
                a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
                if i % 3 == 0:
                    w = rng.randint(-2, 2)
                elif i % 3 == 1:
                    w = rng.randint(-1_000_000, 1_000_000)
                else:
                    w = rng.randint(-5, 5) * (2 * n + 1)
            batch.append((a, b, w))
        events = tuple(batch)
        expected = verify(h, events)
        if i % 8 == 0:
            verify(h, events[::-1], expected)
            scale = 10**12 + 1
            scaled = tuple((a * scale, b * scale, w) for a, b, w in events)
            verify(h * scale, scaled, tuple((k, d * scale) for k, d in expected))


def large_batch():
    # Several thousand simultaneous intervals also test loads beyond int32.
    rng = Random(44007)
    h = 19
    events = tuple((rng.randrange(10), rng.randrange(10, h + 1),
                    rng.randint(-250000, 1000000)) for _ in range(10009))
    answer = verify(h, events)
    assert answer[-1][0] > 2**31
    scale = 10**13 + 11
    expanded = tuple((a * scale, b * scale, w) for a, b, w in events)
    verify(h * scale, expanded, tuple((k, d * scale) for k, d in answer))


if __name__ == "__main__":
    fixed_cases()
    generated_cases()
    large_batch()
    print("All load duration checks passed")
