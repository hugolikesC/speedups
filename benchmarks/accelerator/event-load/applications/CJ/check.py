"""Local correctness checks for the kiln schedule and small-clock control."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def sample(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    h, events = data
    assert type(h) is int and h == horizon and 0 <= h <= 10**15
    assert type(events) is tuple and len(events) == n
    for e in events:
        assert type(e) is tuple and len(e) == 3 and all(type(x) is int for x in e)
        a, b, power = e
        assert 0 <= a <= b <= h and 0 < power <= 1000000
        if h >= 24:
            assert a < b
    for i in range(0, n - 3, 4):
        main, fan, boost, finish = events[i:i + 4]
        assert fan[0] <= main[0] <= boost[0] <= finish[0]
        assert finish[0] <= finish[1] == boost[1] <= main[1] <= fan[1]
        assert main[2] > boost[2] > finish[2] > fan[2]
    assert data == generate(seed, n, horizon)
    return events


def by_tick(horizon, events):
    counts = {}
    for tick in range(horizon):
        load = sum(power for a, b, power in events if a <= tick < b)
        counts[load] = counts.get(load, 0) + 1
    return tuple(sorted(counts.items()))


def verify(horizon, events):
    assert 0 <= horizon <= 512
    answer = direct(horizon, events)
    assert type(answer) is tuple
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert answer == by_tick(horizon, events)
    assert sum(d for _, d in answer) == horizon
    assert sum(v * d for v, d in answer) == sum((b - a) * v for a, b, v in events)


def small():
    # Two idle ticks, two fan-only ticks, four with the main heater
    # and fan, then two each at the two higher settings.
    firing = ((2, 10, 2400), (1, 11, 100), (4, 8, 1800), (6, 8, 1200))
    assert direct(12, firing) == ((0, 2), (100, 2), (2500, 4), (4300, 2), (5500, 2))
    assert direct(8, ((1, 5, 3), (4, 7, -4))) == ((-4, 2), (-1, 1), (0, 2), (3, 3))
    verify(7, ((0, 7, -9), (2, 5, 9), (2, 5, 9), (5, 7, 9), (7, 7, 99)))
    for n, h in ((0, 0), (0, 6), (37, 0), (21, 1), (7, 2), (151, 23), (151, 24), (151, 48)):
        verify(h, sample(67, n, h))

    rng = Random(49105)
    for i in range(240):
        h = rng.randrange(121)
        events = sample(rng.randrange(10**9), i % 67, h)
        verify(h, events)
        if i % 4 == 0:
            signed = tuple((a, b, -w if j % 2 else w) for j, (a, b, w) in enumerate(events))
            verify(h, signed)


def calendar():
    # Three complete days at one tick per quarter-hour.
    base = sample(7901, 72, 288)
    assert base != sample(7902, 72, 288)
    verify(288, base)
    for kiln in range(6):
        start = kiln * 12
        group = base[start:start + 12]
        for day in range(3):
            block = group[4 * day:4 * day + 4]
            assert all(day * 96 <= a < b < (day + 1) * 96 for a, b, _ in block)
            assert tuple(e[2] for e in block) == tuple(e[2] for e in group[:4])
            assert 20 <= block[0][0] - day * 96 - 2 * kiln <= 22

    # Check a high-resolution export without running a dense control.
    factor = 10**12
    stretched = sample(7901, 72, 288 * factor)
    assert stretched == tuple((a * factor, b * factor, w) for a, b, w in base)
    for horizon in (73, 10**15 - 1):
        rounded = sample(7901, 72, horizon)
        for (a, b, power), (x, y, watts) in zip(base, rounded):
            assert power == watts
            # Each mapped boundary is within half a tick, with ties up.
            assert -144 < 288 * x - a * horizon <= 144
            assert -144 < 288 * y - b * horizon <= 144

    # Thirteen firings split unevenly across three days. Truncating
    # the final meter export must leave all earlier records unchanged.
    complete = sample(487, 52, 72)
    for n in (49, 50, 51):
        assert sample(487, n, 72) == complete[:n]
    sample(0, 0, 10**15)
    sample(987654321, 4097, 10**15)


if __name__ == "__main__":
    small()
    calendar()
    print("OK including 240 seeded small schedules and high-resolution exports")
