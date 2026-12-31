"""Small independent checks for production equipment battery schedules."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked_batch(seed, n, horizon):
    batch = generate(seed, n, horizon)
    assert type(batch) is tuple and len(batch) == 2
    h, events = batch
    assert type(h) is int and h == horizon and 0 <= h <= 10**15
    assert type(events) is tuple and len(events) == n <= 200000
    for e in events:
        assert type(e) is tuple and len(e) == 3
        assert all(type(x) is int for x in e)
        a, b, w = e
        assert 0 <= a <= b <= h and -1000000 <= w <= 1000000
        if h:
            assert a < b
    assert batch == generate(seed, n, horizon)
    return events


def compare(h, events):
    assert 0 <= h <= 720
    # Recompute every instantaneous total from the original intervals.
    expected = {}
    for tick in range(h):
        power = sum(w for a, b, w in events if a <= tick < b)
        expected[power] = expected.get(power, 0) + 1
    answer = direct(h, events)
    assert type(answer) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 and
               all(type(x) is int for x in pair) for pair in answer)
    assert answer == tuple(sorted(expected.items()))
    assert sum(d for _, d in answer) == h
    assert sum(w * d for w, d in answer) == sum((b - a) * w for a, b, w in events)


def check_cycles(h, events):
    # At minute resolution or finer, packs dispatched in the first
    # half have time for both charging phases before the shift ends.
    rate = {36: 60, 18: 30, 72: 96, 12: 24}
    checked = 0
    for i, (a, b, draw) in enumerate(events[:-2]):
        if draw <= 0 or a >= h // 2:
            continue
        start, switch, bulk = events[i + 1]
        resume, stop, taper = events[i + 2]
        assert b <= start < switch == resume < stop <= h
        assert -bulk == rate[draw] and 2 * taper == bulk
        used = draw * (b - a)
        restored = -bulk * (switch - start) - taper * (stop - resume)
        assert 0 <= used - restored < -taper
        checked += 1
    assert checked > 0


def check():
    hand = ((0, 6, 36), (7, 9, -60), (9, 12, -30), (2, 6, 18), (6, 8, 12))
    assert direct(13, hand) == ((-60, 1), (-48, 1), (-30, 3), (0, 1),
                                (12, 1), (36, 2), (54, 4))
    compare(13, hand)
    compare(0, ((0, 0, -1),))
    compare(13, ())
    compare(9, ((0, 9, 1000000), (5, 9, -1000000), (5, 5, 12),
                (0, 5, -1000000), (7, 9, 36), (7, 9, 36)))
    rng = Random(29011)
    for seed in range(256):
        h = seed % 64
        events = checked_batch(seed, rng.randrange(61), h)
        compare(h, events)
    for h in (720, 10**15 - 1, 10**15):
        one = checked_batch(173, 259, h)
        two = checked_batch(174, 259, h)
        assert one != two
        for events in (one, two):
            check_cycles(h, events)
            if h == 720:
                compare(h, events)
    assert checked_batch(100, 0, 10**15) == ()
    print("Battery schedule checks passed")


if __name__ == "__main__":
    check()
