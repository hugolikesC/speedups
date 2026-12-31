"""Independent tick counts and analytic checks on long timelines."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _ordered, solve


def literal(horizon, events):
    assert horizon <= 64
    totals = {}
    for t in range(horizon):
        level = sum(w for a, b, w in events if a <= t < b)
        totals[level] = totals.get(level, 0) + 1
    return tuple(sorted(totals.items()))


def verify(horizon, events, expected, also_ordered=True):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert answer == expected, (horizon, events[:8], expected[:8], answer[:8])
    assert sum(span for _, span in answer) == horizon
    assert sum(level * span for level, span in answer) == sum(
        (b - a) * w for a, b, w in events
    )
    if also_ordered and horizon:
        assert _ordered(horizon, events) == expected


def small():
    verify(0, ((0, 0, 10),), ())
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    triples = [(a, b, w) for a in range(4) for b in range(a, 4) for w in (-1, 0, 2)]
    for events in product(triples, repeat=2):
        expected = literal(3, events)
        verify(3, events, expected)
        # Repeat the same geometry on the sparse path.
        scaled = tuple((a * 100, b * 100, w) for a, b, w in events)
        verify(300, scaled, tuple((w, span * 100) for w, span in expected), False)

    rng = Random(962)
    for _ in range(800):
        horizon = rng.randrange(61)
        events = []
        for _ in range(rng.randrange(26)):
            if events and rng.randrange(3) == 0:
                a, b, w = rng.choice(events)
                w = rng.choice((w, -w, 0, 1, -2))
            else:
                a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
                w = rng.choice((-1_000_000, -4, -2, -1, 0, 1, 3, 1_000_000))
            events.append((a, b, w))
        events = tuple(events)
        expected = literal(horizon, events)
        verify(horizon, events, expected)
        verify(horizon, events[::-1], expected, False)


def analytic():
    h = 10**15
    d = h // 8
    verify(h, (), ((0, h),))
    verify(h, ((0, h, -1_000_000),), ((-1_000_000, h),))
    verify(h, ((d, 5*d, 3), (4*d, 7*d, -4)), (
        (-4, 2*d), (-1, d), (0, 2*d), (3, 3*d)
    ))
    verify(h, ((3*d, 5*d, 3), (0, h, 9), (d, 7*d, -11)), (
        (-2, 4*d), (1, 2*d), (9, 2*d)
    ))
    balanced = (
        (0, h, 2), (0, h, -2), (d, 3*d, -4), (3*d, h, -4),
        (d, h, 4), (h, h, 1), (0, h, 0)
    )
    verify(h, balanced, ((0, h),))
    touching = ((d, 2*d, 5), (d, 2*d, -2), (2*d, 6*d, 3), (6*d, h, 3))
    verify(h, touching, ((0, d), (3, 7*d)))
    verify(h, touching + ((d, h, -3),), ((0, h),))
    verify(h, touching[::-1] + ((d, h, -3),), ((0, h),))
    repeated = ((d, 6*d, -2), (0, 0, 7), (d, 6*d, 3), (4*d, 5*d, 0), (d, 6*d, 4))
    verify(h, repeated, ((0, 3*d), (5, 5*d)))
    verify(h, ((0, h, -1), (d, 5*d, -1)), ((-2, 4*d), (-1, 4*d)))
    verify(h, ((h-5, h, 1), (h-4, h, -2), (h-3, h-1, 1)), (
        (-1, 2), (0, h-3), (1, 1)
    ))
    verify(h, ((d, 3*d, -1_000_000),) * 2500, ((-2_500_000_000, 2*d), (0, 6*d)))


def nested():
    # Each shell has two strips of the same width. The innermost one
    # has a single strip of twice that width. Its load exceeds 32 bits.
    n = 10_000
    order = list(range(n))
    Random(142).shuffle(order)
    for width in (1, 2**31 - 1):
        horizon = 2 * n * width
        events = tuple((i * width, horizon - i * width, 100 * (i + 1)) for i in order)
        expected = tuple((50 * j * (j + 1), 2 * width) for j in range(1, n + 1))
        verify(horizon, events, expected, False)


if __name__ == "__main__":
    small()
    analytic()
    nested()
