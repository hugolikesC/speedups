"""Independent tick checks and exact large-span identities."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def direct(horizon, events):
    hist = {}
    for t in range(horizon):
        level = sum(w for a, b, w in events if a <= t < b)
        hist[level] = hist.get(level, 0) + 1
    return tuple(sorted(hist.items()))


def check(horizon, events, expected):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    assert answer == expected, (horizon, events[:5], answer[:10], expected[:10])
    previous = None
    total = 0
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        level, duration = row
        assert type(level) is int and type(duration) is int and duration > 0
        assert previous is None or previous < level
        previous = level
        total += duration
    assert total == horizon


def tiny():
    rng = Random(90812)
    for i in range(840):
        horizon = rng.randrange(90)
        events = []
        for _ in range(rng.randrange(25)):
            if events and rng.randrange(6) == 0:
                a, b, w = rng.choice(events)
                if rng.randrange(2):
                    w = -w
            else:
                a, b = sorted((rng.randrange(horizon + 1), rng.randrange(horizon + 1)))
                w = rng.choice((0, 1, -1, 10**6, -10**6, rng.randrange(-17, 18)))
            events.append((a, b, w))
        events = tuple(events)
        expected = direct(horizon, events)
        check(horizon, events, expected)
        check(horizon, events[::-1], expected)
        # Translating the same window adds only zero-load time.
        outer = 10**15
        shift = outer - horizon - i
        shifted = tuple((a + shift, b + shift, w) for a, b, w in events)
        translated = dict(expected)
        translated[0] = translated.get(0, 0) + outer - horizon
        check(outer, shifted, tuple(sorted(translated.items())))


def boundaries():
    check(0, ((0, 0, 1),), ())
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    h = 10**15
    check(h, (), ((0, h),))
    check(h, ((0, h, -10**6),), ((-10**6, h),))
    check(h, ((h, h, 8), (h, h, -7)), ((0, h),))
    check(h, ((0, h, 4), (0, h, -3), (0, h, -1)), ((0, h),))
    check(h, ((h-7, h-4, -4), (h-10, h-6, 3)),
          ((-4, 2), (-1, 1), (0, h-6), (3, 3)))
    check(h, ((3, h-3, 2), (1, h-1, 3), (2, h-2, -8)),
          ((-5, 2), (-3, h-6), (0, 2), (3, 2)))
    mid = h // 2
    check(h, ((mid, h, 7), (0, mid, 7), (mid, mid, -1), (0, h, 0)),
          ((7, h),))
    check(h, ((mid, h, -2), (mid, h, -2), (0, mid, 4), (0, mid, -1)),
          ((-4, mid), (3, mid)))


def many():
    rng = Random(6721)
    events = []
    for _ in range(12000):
        a, b = sorted((rng.randrange(64), rng.randrange(64)))
        events.append((a, b, rng.randrange(-10**6, 10**6 + 1)))
    events = tuple(events)
    check(63, events, direct(63, events))

    # The ramp rises then falls. Every load returns for an equal duration.
    # Low bits coincide and equal levels can span different partial tables.
    k = 10019
    for stride in (1, 10**9):
        staircase = tuple((i*stride, (2*k-i)*stride, -65536) for i in range(k))
        expected = tuple((-65536*j, 2*stride) for j in range(k, 0, -1))
        check(2*k*stride, staircase, expected)


if __name__ == "__main__":
    tiny()
    boundaries()
    many()
