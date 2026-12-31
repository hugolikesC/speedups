"""Independent tick counts and closed-form checks for the signed sweep."""

from itertools import accumulate, product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def ticks(horizon, events):
    observed = {}
    for t in range(horizon):
        level = sum(weight for a, b, weight in events if a <= t < b)
        observed[level] = observed.get(level, 0) + 1
    return tuple(sorted(observed.items()))


def check(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert sum(span for _, span in result) == horizon
    assert result == expected, (horizon, events[:6], result[:6], expected[:6])


def tiny_cases():
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(0, ((0, 0, 19),), ())
    for a in range(6):
        for b in range(a, 6):
            for load in (-3, 0, 3):
                single = ((a, b, load),)
                check(5, single, ticks(5, single))
    # Every ordered triple on these endpoints, on both sides of the
    # dense cutoff. Include zero-length events, ties and exact opposites.
    for scale in (1, 4):
        atoms = [(scale*a, scale*b, w) for a in range(3)
                 for b in range(a, 3) for w in (-1, 1)]
        for events in product(atoms, repeat=3):
            check(2*scale, events, ticks(2*scale, events))

    rng = Random(31049)
    for case in range(720):
        horizon = rng.randrange(68)
        raw = []
        for _ in range(rng.randrange(25)):
            a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
            weight = rng.choice((-1000000, -2, -1, 0, 1, 2, 1000000, rng.randrange(-90, 91)))
            raw.append((a, b, weight))
            if rng.randrange(6) == 0:
                raw.append((a, b, rng.choice((weight, -weight))))
        events = tuple(raw)
        expected = ticks(horizon, events)
        check(horizon, events, expected)
        check(horizon, tuple(sorted(events)), expected)
        if case % 5 == 0:
            check(horizon, events[::-1], expected)
        if case % 7 == 0:
            scale = 1_234_567_890
            wide = tuple((a * scale, b * scale, w) for a, b, w in events)
            check(horizon * scale, wide, tuple((w, d * scale) for w, d in expected))


def large_coordinates():
    h = 10**15
    p = h // 4
    check(h, (), ((0, h),))
    check(h, ((h, h, 77), (0, h, 0), (0, 0, 2)), ((0, h),))
    check(h, ((1, h-1, -1000000), (1, h-1, 1000000)), ((0, h),))
    check(h, ((2*p, h, -11), (0, 2*p, 9), (2*p, 2*p, 13)),
          ((-11, 2*p), (9, 2*p)))
    nested = ((0, h, -7), (2, h-2, 6), (4, h-4, 4), (6, h-6, -3))
    check(h, nested, ((-7, 4), (-1, 4), (0, h-12), (3, 4)))
    tied = ((0, 2*p, 4), (p, 2*p, -6), (p, 3*p, 7), (2*p, 3*p, -3), (2*p, h, 3))
    check(h, tied, ((3, p), (4, p), (5, p), (7, p)))
    # Multiples of a common 32-bit integer hash modulus. The two
    # consecutive negative levels can also share a hash.
    unit = (1 << 31) - 1
    disjoint = tuple((i*unit, (i+1)*unit, -1-i%2) for i in range(1024))
    check(1024*unit, disjoint[::-1], ((-2, 512*unit), (-1, 512*unit)))


def histogram_boundaries():
    # Nested intervals mirror the ascending staircase across its centre.
    # Each successive cumulative load occupies exactly two grid units.
    for count in (255, 256, 257, 10003):
        sign = -1 if count == 256 else 1
        weights = [sign * (1000000 - i % 997) for i in range(count)]
        loads = sorted(accumulate(weights))
        for unit in (1, 49_000_000_000):
            horizon = 2 * count * unit
            assert horizon <= 10**15
            events = [(i*unit, horizon-i*unit, w) for i, w in enumerate(weights)]
            Random(781).shuffle(events)
            check(horizon, tuple(events), tuple((level, 2*unit) for level in loads))

    # A disjoint input can exhaust the small accumulator on its final span.
    rows = tuple((3*i, 3*i + 3, 128-i) for i in range(256))
    check(768, rows, tuple((w, 3) for w in range(-127, 129)))


if __name__ == "__main__":
    tiny_cases()
    large_coordinates()
    histogram_boundaries()
