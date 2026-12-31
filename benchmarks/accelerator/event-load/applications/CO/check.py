"""Independent checks of station rosters and their power histograms."""

from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def by_tick(horizon, events):
    counts = {}
    for tick in range(horizon):
        level = sum(w for a, b, w in events if a <= tick < b)
        counts[level] = counts.get(level, 0) + 1
    return tuple(sorted(counts.items()))


def checked_roster(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    h, events = data
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    assert data == generate(seed, n, horizon)
    for i, event in enumerate(events):
        assert type(event) is tuple and len(event) == 3
        assert all(type(field) is int for field in event)
        a, b, w = event
        assert 0 <= a <= b <= h and -1000000 <= w <= 1000000
        assert h == 0 or a < b
        if w < 0:
            assert i >= 2
            start, end, landing = events[i - 1]
            assert start < a < b <= end and landing == -2 * w
    return data


def check_small(seed, n, h):
    data = checked_roster(seed, n, h)
    result = direct(*data)
    assert type(result) is tuple and result == by_tick(*data)
    assert all(type(row) is tuple and len(row) == 2
               and type(row[0]) is int and row[0] >= 0
               and type(row[1]) is int and row[1] > 0 for row in result)
    assert sum(duration for _, duration in result) == h
    assert sum(level * duration for level, duration in result) == sum(
        (b - a) * watts for a, b, watts in data[1]
    )


def main():
    # The eight successive readings are 160, 190, 190, 140, 140, 160, 40, 0.
    sample = ((0, 6, 120), (0, 7, 40), (1, 3, 30), (3, 5, -20))
    assert direct(8, sample) == ((0, 1), (40, 1), (140, 2), (160, 2), (190, 2))
    assert direct(3, ((1, 3, -6), (0, 1, -6), (1, 1, 4))) == ((-6, 3),)
    assert direct(0, ()) == ()

    rng = Random(207)
    for _ in range(252):
        check_small(rng.randrange(10**9), rng.randrange(36), rng.randrange(240))
    for h in (0, 1, 4, 16, 64, 95, 96, 97, 480, 481, 672, 673):
        for n in (0, 1, 2, 31):
            check_small(h + n, n, h)

    # Generate only. A tick table would be infeasible at this horizon.
    h = 10**15
    _, events = checked_roster(90, 1024, h)
    assert events != checked_roster(91, 1024, h)[1]
    assert any(a > h // 2 for a, _, _ in events)
    assert any(w < 0 for _, _, w in events)
    assert any((a // 96) % 7 >= 5 for a, _, _ in events)
    print("Lighting roster and histogram checks passed.")


if __name__ == "__main__":
    main()
