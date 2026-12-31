"""Small independent tick checks and closed-form boundary tests."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


def direct(horizon, events):
    ticks = [sum(w for a, b, w in events if a <= t < b) for t in range(horizon)]
    return tuple((load, ticks.count(load)) for load in sorted(set(ticks)))


def verify(horizon, events, expected):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    previous = None
    for entry in answer:
        assert type(entry) is tuple and len(entry) == 2
        load, duration = entry
        assert type(load) is type(duration) is int and duration > 0
        assert previous is None or previous < load
        previous = load
    assert sum(d for _, d in answer) == horizon
    assert sum(load * d for load, d in answer) == sum(
        (b - a) * weight for a, b, weight in events
    )
    assert answer == expected, (horizon, events[:10], answer[:10], expected[:10])


def tiny():
    verify(0, ((0, 0, -1),), ())
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    # A zero net change at 3 separates two different sets of active events.
    verify(6, ((3, 6, -2), (0, 3, -1), (3, 6, 1)), ((-1, 6),))
    rng = Random(70519)
    weights = (-1_000_000, -7, -2, -1, 0, 1, 3, 7, 1_000_000)
    for _ in range(720):
        horizon = rng.randrange(37)
        events = []
        for _ in range(rng.randrange(23)):
            if events and rng.randrange(4) == 0:
                a, b, w = rng.choice(events)
                if rng.randrange(2):
                    w = -w
            else:
                a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
                w = rng.choice(weights)
            events.append((a, b, w))
        events = tuple(events)
        expected = direct(horizon, events)
        verify(horizon, events, expected)
        verify(horizon, events[::-1], expected)


def crossover():
    # With two events the dense path ends at four ticks.
    for horizon in (4, 5):
        triples = [
            (a, b, w)
            for a in range(horizon + 1)
            for b in range(a, horizon + 1)
            for w in (-2, -1, 0, 2)
        ]
        for first in triples:
            for second in triples:
                pair = (first, second)
                verify(horizon, pair, direct(horizon, pair))


def far_apart():
    h = 10**15
    verify(h, (), ((0, h),))
    verify(h, ((0, h, -1_000_000),), ((-1_000_000, h),))
    verify(h, ((h, h, 1),), ((0, h),))
    verify(h, ((1, h - 3, 9),), ((0, 4), (9, h - 4)))
    q = h // 4
    events = ((q, 3 * q, -9), (0, h, 5), (2 * q, 3 * q, 4))
    verify(h, events, ((-4, q), (0, q), (5, 2 * q)))
    # Opposite signs cancel over the interior. The very last tick flips.
    events = (
        (1, h - 1, -7), (0, h, 1_000_000), (h - 1, h, -2),
        (0, h, -999_999), (1, h - 1, 7), (h, h, 10),
    )
    verify(h, events, ((-1, 1), (1, h - 1)))
    # Distinct negative loads can have equal integer hashes.
    events = ((h - 7, h - 1, -2), (h - 6, h - 5, 1), (h - 1, h, -1))
    verify(h, events, ((-2, 5), (-1, 2), (0, h - 7)))
    events = ((11, h - 4, 3), (2, 11, 3), (11, 11, -9))
    verify(h, events, ((0, 6), (3, h - 6)))
    verify(h, ((0, h, -1_000_000),) * 5000, ((-5_000_000_000, h),))


def nested(stride):
    # Each strictly increasing prefix load occupies two mirror-image spans.
    # The innermost interval spans the two central cells.
    count = 10_000
    margin = 7 if stride > 1 else 0
    horizon = 2 * (count * stride + margin)
    rows = []
    expected = [(0, 2 * margin)] if margin else []
    total = 0
    for i in range(count):
        weight = 1 + (i * 73) % 991
        left = margin + i * stride
        rows.append((left, horizon - left, weight))
        total += weight
        expected.append((total, 2 * stride))
    events = tuple(rows[::2] + rows[1::2][::-1])
    verify(horizon, events, tuple(expected))
    if stride > 1:
        # Opposing endpoint changes land in different dictionary batches.
        opposite = tuple((a, b, -w) for a, b, w in events)
        verify(horizon, events + opposite, ((0, horizon),))


if __name__ == "__main__":
    tiny()
    crossover()
    far_apart()
    nested(1)
    nested(1 << 32)
    print("Passed tiny, analytic, dense and sparse load checks")
