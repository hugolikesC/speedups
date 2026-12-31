"""Reproducible checks for the orchard controller log."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from workload import direct, generate
finally:
    sys.path.pop(0)


def per_tick(horizon, events):
    """Read all active commands afresh for every tiny sample."""
    histogram = {}
    for tick in range(horizon):
        load = sum(flow for a, b, flow in events if a <= tick < b)
        histogram[load] = histogram.get(load, 0) + 1
    return tuple(sorted(histogram.items()))


def schedule(seed, n, horizon):
    job = generate(seed, n, horizon)
    assert type(job) is tuple and len(job) == 2
    length, events = job
    assert type(length) is int and length == horizon
    assert type(events) is tuple and len(events) == n
    assert job == generate(seed, n, horizon)
    for i, event in enumerate(events):
        assert type(event) is tuple and len(event) == 3
        assert all(type(v) is int for v in event)
        start, end, flow = event
        assert 0 <= start <= end <= horizon
        assert 20 <= abs(flow) <= 144
        if flow < 0:
            assert i > 0
            a, b, planned = events[i - 1]
            assert a <= start and end == b and planned == -flow
    if n >= 2:
        assert events[0][2] != events[1][2]
    return events


def tiny_cases():
    # The 40 L/min line shuts at tick 4. Two neighbouring turns at 30
    # run continuously over [6, 10). Three ticks have no active line.
    sample = ((1, 7, 40), (4, 7, -40), (3, 6, 24), (6, 9, 30), (9, 10, 30))
    assert direct(12, sample) == ((0, 3), (24, 2), (30, 4), (40, 2), (64, 1))
    assert direct(8, ((1, 5, 3), (4, 7, -4))) == ((-4, 2), (-1, 1), (0, 2), (3, 3))
    assert generate(None, 17, 37) == generate(0, 17, 37)
    for seed in (-371, -12, 0, 1, 173, 10**25):
        for n in (0, 1, 2, 5, 10, 21, 37, 74):
            for horizon in (0, 1, 2, 7, 19, 53, 97):
                events = schedule(seed, n, horizon)
                result = direct(horizon, events)
                assert type(result) is tuple
                assert all(type(row) is tuple and len(row) == 2 for row in result)
                assert all(type(k) is int and type(d) is int and d > 0 for k, d in result)
                assert result == per_tick(horizon, events)
                assert sum(d for _, d in result) == horizon
                assert all(k >= 0 for k, _ in result)


def check_resolution():
    # The same controller program must survive resampling. Large grids
    # are checked by endpoint inequalities without scanning any ticks.
    seconds = 12 * 3600
    n = 384
    base = schedule(71, n, seconds)
    assert base != schedule(-71, n, seconds)
    assert base[:37] == schedule(71, 37, seconds)
    assert any(w < 0 for _, _, w in base)
    assert any(a1 > a2 for (a1, _, _), (a2, _, _) in zip(base, base[1:]))
    pulses = [(a, b) for a, b, w in base if w > 0]
    assert {a // 14400 for a, _ in pulses} == {0, 1, 2}
    assert any(b == start for (_, b), (start, _) in zip(pulses, pulses[1:]))
    pulses.sort()
    assert any(b > start for (_, b), (start, _) in zip(pulses, pulses[1:]))
    for a, b, flow in base:
        assert a // 14400 == (b - 1) // 14400
        assert (b - a) % 60 == 0
        if flow > 0:
            assert 480 <= b - a <= 720
        else:
            assert 60 <= b - a <= 360
    for horizon in (0, 1, 113, 10**15 - 1, 10**15):
        grid = schedule(71, n, horizon)
        for (a, b, w), (first, stop, load) in zip(base, grid):
            assert w == load
            assert (first - 1) * seconds < a * horizon <= first * seconds
            assert (stop - 1) * seconds < b * horizon <= stop * seconds


if __name__ == "__main__":
    tiny_cases()
    check_resolution()
    print("ok")
