"""Independent daily simulation and archive accounting checks."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _day, direct, generate


def vector(row, size):
    assert type(row) is tuple and len(row) == size
    assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    vector(state, 7)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and len(schedule) == 7
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            vector(row, 8)
        assert step[2][1] == int(i in (0, 2, 4))
        assert step[0][-1] > 0 if i == 6 else step[0][-1] == 0
    assert state[2] > state[3] > state[4] > 0
    assert state[5] == sum(state[2:5]) and state[6] == 0


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 128
    for i in range(ticks):
        matrix = schedule[i % len(schedule)]
        before = state
        state = tuple(
            row[-1] + sum(row[k] * before[k] for k in range(len(before)))
            for row in matrix
        )
        assert state[5] == sum(state[2:5])
        if i % 7 in (0, 2, 4):
            assert state[1] == 0 and state[3:5] == before[2:4]
            assert state[2] > before[2] + before[1]
            assert state[6] - before[6] == state[2]
        else:
            assert state[1] > before[1] and state[2:] == before[2:]
        assert (state[0] > before[0]) == (i % 7 == 6)
    return state


def hand_check():
    # Three feeds send two records each, plus one daily import. Monday,
    # Wednesday and Friday save 36, 50 and 64 records. After Sunday the
    # fourth feed raises intake to nine, making Monday's copy 87 records.
    state = (3, 4, 25, 15, 10, 50, 0)
    week = tuple(_day(2, 1, int(i == 6), i in (0, 2, 4)) for i in range(7))
    for ticks, expected in (
        (0, state),
        (1, (3, 0, 36, 25, 15, 76, 36)),
        (3, (3, 0, 50, 36, 25, 111, 86)),
        (7, (4, 14, 64, 50, 36, 150, 150)),
        (8, (4, 0, 87, 64, 50, 201, 237)),
    ):
        validate((state, week, ticks))
        assert simulate(state, week, ticks) == expected
        assert direct(state, week, ticks) == expected


def check(seed, ticks):
    job = generate(seed, ticks)
    validate(job)
    state, schedule, count = job
    assert count == ticks
    assert generate(seed, ticks) == job
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    previous = state[0] - schedule[6][0][-1]
    intake = tuple(
        previous * (day[1][0] + day[2][0]) + day[1][-1] + day[2][-1]
        for day in schedule
    )
    assert state[3] - state[4] == intake[1] + intake[2]
    assert state[2] - state[3] == intake[3] + intake[4]
    assert state[1] == intake[5] + intake[6]
    result = direct(*job)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == simulate(*job), (seed, ticks, result)


if __name__ == "__main__":
    hand_check()
    for horizon in range(16):
        check(0, horizon)
    rng = Random(87190)
    for _ in range(260):
        check(rng.randint(-(2**90), 2**90), rng.randrange(99))
