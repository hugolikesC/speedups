"""Small reproducible controls for exact scheduling histograms."""

import sys
from collections import Counter
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from candidate import solve
finally:
    sys.path.pop(0)


def direct(horizon, events):
    """Compute every tiny tick independently of all other ticks."""
    observed = Counter(
        sum(weight for a, b, weight in events if a <= t < b)
        for t in range(horizon)
    )
    return tuple(sorted(observed.items()))


def check(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(type(row) is tuple and len(row) == 2 for row in result)
    assert all(type(x) is int and type(d) is int and d > 0 for x, d in result)
    assert sum(d for _, d in result) == horizon
    assert all(result[i - 1][0] < result[i][0] for i in range(1, len(result)))
    assert result == expected, (horizon, len(events), result[:8], expected[:8])


def random_stream(rng, horizon, n):
    events = []
    for _ in range(n):
        if events and rng.randrange(5) == 0:
            a, b, w = rng.choice(events)
            if rng.randrange(2):
                w = -w
        else:
            a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
            w = rng.choice((0, -1_000_000, 1_000_000, rng.randint(-20, 20)))
        events.append((a, b, w))
    rng.shuffle(events)
    return tuple(events)


def tiny():
    check(0, ((0, 0, 7),), ())
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    # Every pair of signed unit or zero contributions on a three-tick clock.
    choices = [(a, b, w) for a in range(4) for b in range(a, 4) for w in (-1, 0, 1)]
    for first in choices:
        for second in choices:
            pair = (first, second)
            check(3, pair, direct(3, pair))

    rng = Random(18327)
    for trial in range(768):
        horizon = rng.randrange(31)
        count = rng.randrange(40) if trial % 12 else rng.randrange(124, 151)
        events = random_stream(rng, horizon, count)
        check(horizon, events, direct(horizon, events))

    # A compressible prefix followed by dispersed endpoints. The remainder
    # must contribute even after the endpoint table fills.
    head = ((1, 34, 8), (1, 34, -7)) * 65
    tail = tuple((i, i + 7, 3 - i % 9) for i in range(80))
    for events in (head + tail, tail + head, random_stream(rng, 21, 10001)):
        check(90, events, direct(90, events))


def long_horizons():
    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((0, h, -1_000_000),), ((-1_000_000, h),))
    check(h, ((11, 18, -4),), ((-4, 7), (0, h - 7)))
    check(h, ((h - 2, h, 7),), ((0, h - 2), (7, 2)))
    check(h, ((h, h, -4), (0, 0, 3), (1, h, 0)), ((0, h),))
    check(h, ((5, h - 5, -19), (6, h - 6, 8), (2, h - 2, 11)),
          ((-8, 2), (0, h - 8), (11, 6)))
    p = h // 2
    check(h, ((p, h, -8), (0, p, 2), (p, h, 10), (p, p, 5)), ((2, h),))
    check(h, ((1, h - 1, 7), (1, h - 1, -7)) * 80, ((0, h),))
    check(h, ((1, h, -1_000_000),) * 3000, ((-3_000_000_000, h - 1), (0, 1)))


def crossover():
    # The first full-span event gives one endpoint. Eight dispersed events
    # take the count from 15 to 17 across the 16-key admission boundary.
    varied = tuple((i, i + 20, i) for i in range(1, 9))
    scale = 10**13
    for n in (127, 128, 129):
        for repeats in (26, 27):
            prefix = ((0, 50, 3),) * repeats + varied
            events = prefix + ((2, 34, -1),) * (n - len(prefix))
            want = direct(50, events)
            check(50, events, want)
            check(50, events[::-1], want)
            stretched = tuple((a * scale, b * scale, w) for a, b, w in events)
            check(50 * scale, stretched, tuple((k, d * scale) for k, d in want))

    # Exactly one full partial histogram and no residual entries.
    stripe = tuple((i, i + 1, i - 2048) for i in range(4096))
    check(4096, stripe, tuple((i, 1) for i in range(-2048, 2048)))


def mirrored_staircase():
    # Nested intervals give every successive prefix sum exactly two strips
    # of equal width. The ascending and descending visits span many partial
    # histograms. All loads share their low 17 bits.
    size = 12000
    width = 10**10
    horizon = 2 * size * width
    events = []
    expected = []
    level = 0
    for i in range(size):
        weight = (1 + i % 7) << 17
        events.append((i * width, horizon - i * width, weight))
        level += weight
        expected.append((level, 2 * width))
    Random(804).shuffle(events)
    check(horizon, tuple(events), tuple(expected))


if __name__ == "__main__":
    tiny()
    long_horizons()
    crossover()
    mirrored_staircase()
    print("ok")
