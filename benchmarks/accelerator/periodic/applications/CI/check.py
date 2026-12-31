"""Check the workshop model against literal simultaneous affine updates."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def reference(state, schedule, ticks):
    for i in range(ticks):
        previous = state + (1,)
        state = tuple(sum(a * b for a, b in zip(row, previous))
                      for row in schedule[i % len(schedule)])
    return state


def valid(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in values)


def check(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3
    state, schedule, count = job
    assert type(count) is int and count == ticks
    valid(state, 6)
    assert type(schedule) is tuple and len(schedule) == 5
    for day in schedule:
        assert type(day) is tuple and len(day) == 6
        for row in day:
            valid(row, 7)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    answer = direct(*job)
    assert generate(seed, ticks) == job
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == reference(*job), (seed, ticks, answer)


def hand_week():
    # Twelve jobs per day on average. Monday receives 16, bonds 9 and
    # finishes 9. Tuesday receives 11, bonds 15 and finishes 13.
    expected = (
        (4, 10, 4, 0, 0, 0),
        (11, 9, 5, 9, 11, 5),
        (7, 15, 1, 22, 18, 6),
        (6, 14, 4, 34, 24, 10),
        (2, 12, 2, 50, 26, 12),
        (4, 10, 4, 60, 30, 16),
        (11, 9, 5, 69, 41, 21),
    )
    for ticks, answer in enumerate(expected):
        job = generate(0, ticks)
        assert direct(*job) == reference(*job) == answer
    start, schedule, _ = generate(0, 1)
    assert direct(start, schedule[::-1], 1) != expected[1]


def capacity():
    # Every combination of intake, finishing loss and midweek transfer
    # at the smallest starting queues and production rate.
    for seed in range(64):
        opening, schedule, _ = generate(seed, 5)
        previous = opening
        for i, day in enumerate(schedule):
            current = reference(previous, (day,), 1)
            assert min(current) >= 0
            assert current[4] - previous[4] == current[0]
            assert current[5] - previous[5] == current[2]
            arrivals = (16 + (seed & 3), 11, 13, 8, 12)[i]
            assert sum(current[:4]) - sum(previous[:4]) == arrivals
            previous = current
        assert previous[0] == opening[0] + (seed & 3)
        assert previous[1] == opening[1]
        assert previous[2] == opening[2] + ((seed >> 2) & 3)


if __name__ == "__main__":
    hand_week()
    capacity()
    rng = Random(1837)
    for _ in range(240):
        check(rng.randrange(-(1 << 100), 1 << 100), rng.randrange(81))
    print("Passed hand week, 64 capacity plans and 240 random comparisons.")
