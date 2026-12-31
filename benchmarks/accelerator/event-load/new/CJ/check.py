"""Small exact checks of studio equipment records and the dense control."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def records(seed, count, horizon):
    data = generate(seed, count, horizon)
    assert type(data) is tuple and len(data) == 2
    h, events = data
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == count
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(x) is int for x in event)
        a, b, watts = event
        assert 0 <= a <= b <= h and (not h or a < b)
        assert -1_000_000 <= watts <= 1_000_000
    assert generate(seed, count, horizon) == data
    return events


def check(h, events, expected=None):
    assert 0 <= h <= 360
    by_level = {}
    for second in range(h):
        level = sum(w for a, b, w in events if a <= second < b)
        by_level[level] = by_level.get(level, 0) + 1
    actual = direct(h, events)
    assert type(actual) is tuple
    for entry in actual:
        assert type(entry) is tuple and len(entry) == 2
        assert all(type(x) is int for x in entry) and entry[1] > 0
    assert actual == tuple(sorted(by_level.items()))
    assert sum(seconds for _, seconds in actual) == h
    assert sum(w * d for w, d in actual) == sum((b - a) * w for a, b, w in events)
    if expected is not None:
        assert actual == expected
    return actual


def main():
    # Two recharges draw 600 W in total with both steady devices running.
    check(10, ((1, 9, 100), (0, 10, 40), (1, 3, 460), (3, 7, -50), (7, 9, 460)),
          ((40, 2), (90, 4), (600, 4)))
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(3, ((0, 3, 9), (0, 1, -9), (1, 3, -9), (2, 2, 27)), ((0, 3),))
    check(0, records(3, 9, 0), ())
    check(33, records(2, 0, 33), ((0, 33),))

    rng = Random(31871)
    for seed in range(240):
        h = seed if seed < 12 else rng.randrange(361)
        n = rng.randrange(75)
        events = records(seed, n, h)
        assert all(level >= 0 for level, _ in check(h, events))

        arbitrary = []
        for _ in range(n):
            a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
            arbitrary.append((a, b, rng.randint(-1_000_000, 1_000_000)))
        check(h, tuple(arbitrary))

    # Large timestamps need no dense storage. Check that adjustments stay
    # inside the corresponding lighting intervals, even in partial records.
    for h in (2**36 + 13, 10**15):
        events = records(761, 501, h)
        assert events != records(762, 501, h)
        assert any(a > 2**32 for a, _, _ in events)
        assert any(w < 0 for _, _, w in events)
        for i, (a, b, w) in enumerate(events):
            if w < 0:
                assert any(x <= a and b <= y and v == -2 * w
                           for x, y, v in events[:i])
    assert records(4, 0, 10**15) == ()
    print('All studio checks passed.')


if __name__ == '__main__':
    main()
