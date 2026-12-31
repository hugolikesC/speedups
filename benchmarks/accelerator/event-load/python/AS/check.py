"""Independent tick counts and analytic cases for sparse and dense timelines."""

from collections import Counter
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def verify(horizon, events, expected):
    assert type(events) is tuple and 0 <= horizon <= 10**15
    assert len(events) <= 200000
    assert all(0 <= a <= b <= horizon and abs(w) <= 1000000
               for a, b, w in events)
    actual = solve(horizon, events)
    assert type(actual) is tuple
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert all(a[0] < b[0] for a, b in zip(actual, actual[1:]))
    assert sum(t for _, t in actual) == horizon
    assert sum(v*t for v, t in actual) == sum(w*(b-a) for a, b, w in events)
    assert actual == expected, (horizon, events[:8], actual[:8], expected[:8])


def literal(horizon, events):
    return Counter(sum(w for a, b, w in events if a <= t < b)
                   for t in range(horizon))


def small():
    rng = Random(28571)
    for trial in range(720):
        h = rng.randrange(42)
        events = []
        for _ in range(rng.randrange(28)):
            a, b = sorted((rng.randrange(h+1), rng.randrange(h+1)))
            w = rng.choice((0, -2, -1, 1, 2, -10**6, 10**6, rng.randrange(-20, 21)))
            events.append((a, b, w))
            if not rng.randrange(7):
                events.append((a, b, -w))
            if not rng.randrange(11):
                events.append((a, b, w))
        rng.shuffle(events)
        events = tuple(events)
        counts = literal(h, events)
        verify(h, events, tuple(sorted(counts.items())))
        if trial % 4 == 0:
            # Translation leaves every nonzero duration intact. Only the
            # idle time outside the translated interval needs adding.
            total = 10**15
            offset = rng.choice((0, total-h, total//2))
            shifted = tuple((a+offset, b+offset, w) for a, b, w in events)
            counts[0] += total-h
            verify(total, shifted, tuple(sorted(counts.items())))


def analytic():
    h = 10**15
    mid = h//2
    verify(0, ((0, 0, 19),), ())
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(h, (), ((0, h),))
    verify(h, ((0, h, -7),), ((-7, h),))
    verify(h, ((0, h, 7), (1, h-1, -10), (2, h-2, 3)),
           ((-3, 2), (0, h-4), (7, 2)))
    verify(h, ((0, mid, -17), (mid, h, -17), (mid, mid, 10**6),
               (0, mid, 5), (mid, h, 5)), ((-12, h),))
    verify(h, ((h-5, h-1, 3), (h-4, h, -5), (h-2, h-1, 2)),
           ((-5, 1), (-2, 2), (0, h-4), (3, 1)))
    verify(h, ((mid+1, mid+5, 3), (mid+4, mid+7, -4))*24,
           ((-96, 2), (-24, 1), (0, h-6), (72, 3)))
    verify(h, ((mid, mid+10, 8), (mid, mid+10, -8))*50, ((0, h),))
    verify(h, ((0, h, -10**6),)*5000, ((-5_000_000_000, h),))

    # The three probes lie near mid. A different event breaks the window
    # on the left or right after some of its changes have been recorded.
    for edge in (0, h-2):
        events = ((mid, mid+4, 7), (edge, edge+2, -3), (mid+4, mid+5, 7),
                  (mid+1, mid+2, 6), (mid+1, mid+2, -6))
        verify(h, events, ((-3, 2), (0, h-7), (7, 5)))

    # Opposite changes at a single time may land on different sides of
    # the aggregation limit. The intermediate levels never occupy a tick.
    positive = tuple((4*i*mid//1000, (4*i+1)*mid//1000, i+1)
                     for i in range(300))
    verify(h, positive + tuple((a, b, -w) for a, b, w in reversed(positive)), ((0, h),))


def separated():
    h = 10**15
    a, b = h//4, 3*h//4
    for copies in (1, 29):
        events = ((a, b, 9), (a+1, b+1, -3), (a+2, b+2, -2))*copies
        verify(h, events, ((-5*copies, 1), (-2*copies, 1), (0, h-b+a-2),
                           (4*copies, b-a-2), (6*copies, 1), (9*copies, 1)))
    verify(h, ((a, b, 5), (a+1, b, -5)), ((0, h-1), (5, 1)))
    verify(h, ((a, b, 5), (a, b+1, -5)), ((-5, 1), (0, h-1)))
    for outside in ((a+200, b-1, -4), (a+1, b-200, -4)):
        events = ((a, b, 1), outside, (a, b, 2), (a, b, -1), (a, b, 2))
        verify(h, events, ((0, h-201), (4, 201)))

    # Insert a long constant-load gap into a short timeline. Every event
    # crosses the cut, so the added duration belongs to the sum of weights.
    rng = Random(412)
    for n in range(2, 82):
        side = rng.randrange(1, n+1)
        source = tuple((rng.randrange(side), side+rng.randrange(side), rng.randrange(-7, 8))
                       for _ in range(n))
        counts = literal(2*side, source)
        counts[sum(w for _, _, w in source)] += b-a
        counts[0] += h-(b-a)-2*side
        verify(h, tuple((a+i, b+j, w) for i, j, w in source), tuple(sorted(counts.items())))


def many():
    # The first tour holds each signed level one unit. The second holds
    # the same levels for two units. Copies land in different partials.
    size = 5001
    for unit, base, h in ((1, 0, 3*size), (1 << 35, 1 << 40, 10**15)):
        events = []
        expected = []
        for i in range(size):
            value = (i+1)*128 * (-1 if i % 2 else 1)
            a = base + i*unit
            b = base + (size+2*i)*unit
            events.extend(((a, a+unit, value), (b, b+2*unit, value)))
            expected.append((value, 3*unit))
        if h > 3*size*unit:
            expected.append((0, h-3*size*unit))
        Random(779).shuffle(events)
        verify(h, tuple(events), tuple(sorted(expected)))

    # Signed odd weights make nested levels 1, -2, 3, -4, ... . Each
    # outer level appears on both sides of the innermost interval.
    h = 10**15
    step = 1 << 32
    size = 1301
    events, expected = [], []
    for i in range(size):
        sign = -1 if i % 2 else 1
        events.append((i*step, h-i*step, sign*(2*i+1)))
        duration = 2*step if i+1 < size else h-2*i*step
        expected.append((sign*(i+1), duration))
    Random(613).shuffle(events)
    verify(h, tuple(events), tuple(sorted(expected)))


if __name__ == "__main__":
    small()
    analytic()
    separated()
    many()
    print("720 random, 180 translated, 80 split, analytic and two 10002-event cases passed")
