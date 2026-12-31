"""Independent tick oracle, closed interval totals and sparse stress cases."""

from itertools import product
from os.path import dirname
from random import Random
import sys

sys.path.insert(0, dirname(__file__))
from candidate import solve


def literal(horizon, events):
    assert horizon <= 40
    counts = {}
    for t in range(horizon):
        load = sum(w for a, b, w in events if a <= t < b)
        counts[load] = counts.get(load, 0) + 1
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert result == expected, (horizon, events[:10], expected[:12], result[:12])
    last = None
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        load, duration = pair
        assert type(load) is type(duration) is int and duration > 0
        assert last is None or load > last
        last = load
    assert sum(d for _, d in result) == horizon
    assert sum(w*d for w, d in result) == sum((b-a)*w for a, b, w in events)
    return result


def check_tiny():
    rng = Random(781202)
    for trial in range(720):
        horizon = rng.randrange(36)
        source = []
        for _ in range(rng.randrange(26)):
            if source and not rng.randrange(5):
                a, b, w = rng.choice(source)
                w *= rng.choice((-1, 1))
            else:
                a, b = sorted((rng.randrange(horizon+1), rng.randrange(horizon+1)))
                w = rng.choice((-1000000, -2, -1, 0, 1, 2, 1000000, rng.randrange(-23, 24)))
            source.append((a, b, w))
        if trial % 3:
            source.sort(reverse=trial % 3 == 2)
        events = tuple(source)
        expected = literal(horizon, events)
        saved = verify(horizon, events, expected)
        # Stretch each tick into a disjoint block and add idle margins.
        # This also checks concentrated changes far from the origin.
        for factor in (1, 1 << 38):
            end = 10**15
            origin = (1 << 48) + trial
            moved = tuple((origin + a*factor, origin + b*factor, w)
                          for a, b, w in reversed(events))
            scaled = {w: d*factor for w, d in expected}
            scaled[0] = scaled.get(0, 0) + end - factor*horizon
            verify(end, moved, tuple(sorted(scaled.items())))
        assert saved == expected


def check_examples():
    h = 10**15
    q = h // 4
    verify(0, ((0, 0, 7),), ())
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(h, (), ((0, h),))
    verify(h, ((h, h, -6), (0, 0, 5), (0, h, 0)), ((0, h),))
    verify(h, ((0, h, -3),), ((-3, h),))
    verify(h, ((0, h, 13), (0, h, -13)), ((0, h),))
    verify(h, ((q, 2*q, 1000000),) * 10001, ((0, 3*q), (10001000000, q)))
    verify(h, ((2*q, h, -3), (0, 2*q, -3), (2*q, 2*q, 83)), ((-3, h),))
    verify(h, ((q, 3*q, -5), (2*q, h, -9), (q, 2*q, -7), (0, h, 5), (q, 2*q, 7)),
           ((-9, q), (-4, q), (0, q), (5, q)))
    verify(h, ((3, h-3, -2), (4, h-4, 2), (1, h-1, 4), (0, h, -10), (2, h-2, 6)),
           ((-10, 2), (-6, 2), (-2, 2), (0, h-6)))
    verify(h, ((h-9, h, -1000000), (0, 3, 1000000), (q, q+7, 1000000),
               (3, 7, -1), (q+7, q+12, -2)),
           ((-1000000, 9), (-2, 5), (-1, 4), (0, h-28), (1000000, 10)))
    verify(h, ((h-6, h, -2), (h-5, h-2, 5), (h-4, h-2, -3)),
           ((-2, 3), (0, h-4), (3, 1)))
    verify(h, ((0, h, -2), (2, 5, 3), (10, 13, 7)),
           ((-2, h-6), (1, 3), (5, 3)))


def check_triples():
    # Every ordering of three nonempty signed unit-load intervals on
    # three ticks, also enlarged beyond the dense-table threshold.
    pool = tuple((a, b, w) for a in range(3) for b in range(a+1, 4) for w in (-1, 1))
    for events in product(pool, repeat=3):
        expected = literal(3, events)
        verify(3, events, expected)
        verify(30, tuple((10*a, 10*b, w) for a, b, w in events),
               tuple((load, 10*d) for load, d in expected))


def check_many_levels():
    h, count = 10**15, 1100
    windows = tuple((4*i, 4*i+2, i+1) for i in range(count))
    expected = ((0, h-2*count),) + tuple((i+1, 2) for i in range(count))
    verify(h, windows, expected)
    verify(h, windows[::-1], expected)
    # An overlap with the second window invalidates an ordered scan after
    # more than a thousand distinct loads have already been counted.
    verify(h, windows + ((5, 6, -2),),
           ((0, h-2*count+1), (1, 2), (2, 1)) + expected[3:])
    ramp = tuple((h-i, h, 1) for i in range(1, count+1))
    verify(h, ramp, ((0, h-count),) + tuple((i+1, 1) for i in range(count)))


def check_sparse_groups():
    # Three windows per group. Positive load lasts two units and its
    # opposite lasts three. All timestamps share 22 low zero bits.
    h = 10**15
    events, expected = [], {0: h}
    for k in range(4096):
        i = (1543 * k) % 4096
        a = i << 37
        unit = (1 + i % 5) << 22
        load = 1 + i % 1009
        events.extend(((a + unit, a + 3*unit, -2*load),
                       (a, a + 4*unit, load),
                       (a + 4*unit, a + 5*unit, -load)))
        expected[load] = expected.get(load, 0) + 2*unit
        expected[-load] = expected.get(-load, 0) + 3*unit
        expected[0] -= 5*unit
    assert len(events) == 12288
    verify(h, tuple(events), tuple(sorted(expected.items())))


if __name__ == "__main__":
    check_tiny()
    check_examples()
    check_triples()
    check_many_levels()
    check_sparse_groups()
    print("720 random and 1728 exhaustive tick oracles, transformed cases and analytic controls passed")
