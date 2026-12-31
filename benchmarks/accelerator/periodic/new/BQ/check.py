"""Independent simultaneous updates, manual dispatch ledger and stock checks."""

import sys
from itertools import cycle, islice
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def tick(old, rule):
    next_values = []
    for row in rule:
        value = row[-1]
        for j, quantity in enumerate(old):
            value += row[j] * quantity
        next_values.append(value)
    return tuple(next_values)


def vector(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in values)


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    vector(state, 7)
    assert all(4 <= x <= 35 for x in state[:3])
    assert state[3:] == (0, 0, 0, 0)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and 6 <= len(schedule) <= 10
    gaps = set()
    route = ""
    for step in schedule:
        assert type(step) is tuple and len(step) == 7
        for row in step:
            vector(row, 8)
        west, middle, east, left, right, motion, wait = step
        assert middle[-1] == 0 and 4 <= west[-1] + east[-1] <= 35
        assert all(row[3:7] == (0, 0, 0, 0) for row in step[:3])
        assert left[3:] == (1, 0, 0, 0, 0) and right[3:] == (0, 1, 0, 0, 0)
        assert motion[3:] == (0, 0, 1, 0, 0) and wait[3:] == (0, 0, 0, 1, 0)
        assert 3 <= wait[0] == wait[1] == wait[2] <= 10
        if east[-1]:
            route += "W"
            assert west[-1] == 0 and east[:3] == (0, 0, 0)
            assert west[:3] == (0, 1, 0) and middle[:3] == (0, 0, 1)
            assert left[:3] == (1, 0, 0) and right[:3] == (0, 0, 0)
            assert motion[0] == 0
            gaps.add(motion[1:3])
        else:
            route += "E"
            assert west[:3] == (0, 0, 0)
            assert middle[:3] == (1, 0, 0) and east[:3] == (0, 1, 0)
            assert left[:3] == (0, 0, 0) and right[:3] == (0, 0, 1)
            assert motion[2] == 0
            gaps.add(motion[:2])
    assert set(route) == {"W", "E"}
    assert "WWW" in route * 2 or "EEE" in route * 2
    assert len(gaps) == 1
    west_gap, east_gap = gaps.pop()
    assert 6 <= west_gap <= 13 and 8 <= east_gap <= 15


def manual():
    opening = (5, 8, 4, 0, 0, 0, 0)
    west = (
        (0, 1, 0, 0, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 0, 0, 0, 7), (1, 0, 0, 1, 0, 0, 0, 0),
        (0, 0, 0, 0, 1, 0, 0, 0), (0, 6, 10, 0, 0, 1, 0, 0),
        (4, 4, 4, 0, 0, 0, 1, 0),
    )
    east = (
        (0, 0, 0, 0, 0, 0, 0, 9), (1, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0), (0, 0, 0, 1, 0, 0, 0, 0),
        (0, 0, 1, 0, 1, 0, 0, 0), (6, 10, 0, 0, 0, 1, 0, 0),
        (3, 3, 3, 0, 0, 0, 1, 0),
    )
    longer = (west[:2] + ((0, 0, 0, 0, 0, 0, 0, 10),) + west[3:6]
              + ((5, 5, 5, 0, 0, 0, 1, 0),))
    schedule = (west, east, longer)
    # Eight totes move six metres and four move ten. The first four
    # minutes of waiting apply to all seventeen opening totes.
    answers = (opening, (8, 4, 7, 5, 0, 88, 68), (9, 8, 4, 5, 7, 176, 125),
               (8, 4, 10, 14, 7, 264, 230), (4, 10, 7, 22, 7, 388, 318),
               (9, 4, 10, 22, 14, 512, 381))
    current = opening
    for t, (step, expected) in enumerate(zip(cycle(schedule), answers)):
        assert current == expected == direct(opening, schedule, t)
        current = tick(current, step)
    assert direct(opening, (east, west), 2) == (5, 8, 7, 9, 4, 220, 139)


def test_seed(seed, ticks):
    job = generate(seed, ticks)
    validate(job)
    opening, schedule, requested = job
    assert requested == ticks and generate(seed, ticks) == job
    assert generate(seed, 0) == (opening, schedule, 0)
    assert generate(seed, 10**15) == (opening, schedule, 10**15)
    # Cover every phase on both sides of a wrap plus a random horizon.
    end = max(2 * len(schedule) + 1, ticks)
    assert end <= 100
    expected = opening
    received = sum(opening[:3])
    for t, step in enumerate(islice(cycle(schedule), end + 1)):
        if t <= 2 * len(schedule) + 1 or t == ticks:
            actual = direct(opening, schedule, t)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == expected, (seed, t, actual, expected)
            assert sum(actual[:5]) == received
            assert all(4 <= value <= 35 for value in actual[:3])
        expected = tick(expected, step)
        received += step[0][-1] + step[2][-1]
    return len(schedule)


if __name__ == "__main__":
    manual()
    rng = Random(7819)
    seeds = [0, 1, -1, 1 << 200] + [rng.randint(-(1 << 70), 1 << 70) for _ in range(256)]
    periods = {test_seed(seed, rng.randint(0, 100)) for seed in seeds}
    assert periods == {6, 7, 8, 9, 10}
    # No batch ever exceeds 35 totes. Both cumulative rates remain bounded.
    assert max(2 * 35 * 15, 3 * 35 * 10) * 10**15 < 2**60
    print("All generation, order, simultaneous update and conservation checks passed.")
