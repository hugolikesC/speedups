"""Small press-floor accounting checks, including the drying delay."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 80
    for t in range(ticks):
        before = state
        state = tuple(row[-1] + sum(v * weight for v, weight in zip(before, row))
                      for row in schedule[t % len(schedule)])
    return state


def inspect_job(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, horizon = job
    assert type(horizon) is int and horizon == ticks and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 8
    assert all(type(x) is int and 0 < x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 4 <= len(schedule) <= 9
    back_for_front = {
        (8, 6, 5, 3): (2, 2, 1, 9),
        (3, 4, 2, 12): (1, 1, 1, 6),
        (13, 7, 9, 5): (4, 3, 6, 5),
        (4, 11, 8, 6): (2, 5, 3, 6),
        (7, 8, 11, 7): (3, 2, 3, 7),
    }
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert step[0][:-1] == (0,) * 8
        assert step[1][:-1] == (1, 0, 0, 0, 0, 0, 0, 0)
        assert -5 <= step[1][-1] <= -1
        assert step[2] == (0, 1, 0, 0, 0, 0, 0, 0, 0)
        assert step[3] == (0, 0, 1, 1, 0, 0, 0, 0, 0)
        planned = schedule[i - 1][0][-1] + step[1][-1]
        assert planned in (100, 160, 200, 250, 400, 500, 800, 1000, 1500)
        front = tuple(row[0] for row in step[4:])
        reverse_step = schedule[(i + 2) % len(schedule)]
        assert tuple(row[2] for row in reverse_step[4:]) == back_for_front[front]
        for colour, row in enumerate(step[4:]):
            assert row[1] == row[3] == 0
            assert row[4:8] == tuple(int(colour == j) for j in range(4))
            assert 10 <= row[8] <= 79
    assert 0 <= state[0] - schedule[-1][0][-1] <= 12
    assert 0 <= state[1] - schedule[-2][0][-1] - schedule[-1][1][-1] <= 12
    assert 0 <= state[2] - schedule[-3][0][-1] - schedule[-2][1][-1] <= 12


def check_run(state, schedule, ticks, expected=None):
    reference = simulate(state, schedule, ticks)
    if expected is not None:
        assert reference == expected
    result = direct(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == reference, (ticks, result, reference)


def hand_example():
    state = (10, 7, 5, 30, 100, 200, 300, 400)
    first = (
        (0, 0, 0, 0, 0, 0, 0, 0, 12),
        (1, 0, 0, 0, 0, 0, 0, 0, -2),
        (0, 1, 0, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 1, 0, 0, 0, 0, 0),
        (2, 0, 5, 0, 1, 0, 0, 0, 1),
        (3, 0, 4, 0, 0, 1, 0, 0, 2),
        (4, 0, 3, 0, 0, 0, 1, 0, 3),
        (5, 0, 2, 0, 0, 0, 0, 1, 4),
    )
    second = (
        (0, 0, 0, 0, 0, 0, 0, 0, 15),
        (1, 0, 0, 0, 0, 0, 0, 0, -1),
        (0, 1, 0, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 1, 0, 0, 0, 0, 0),
        (3, 0, 1, 0, 1, 0, 0, 0, 4),
        (1, 0, 2, 0, 0, 1, 0, 0, 3),
        (2, 0, 3, 0, 0, 0, 1, 0, 2),
        (4, 0, 4, 0, 0, 0, 0, 1, 1),
    )
    # Cyan first rises by 10*2 + 5*5 + 1. The seven drying sheets
    # reach the reverse press only on the second tick.
    check_run(state, (first, second), 0, state)
    check_run(state, (first, second), 1, (12, 8, 7, 35, 146, 252, 358, 464))
    check_run(state, (first, second), 2, (15, 11, 8, 42, 193, 281, 405, 541))
    check_run(state, (first, second), 3, (12, 13, 11, 50, 264, 360, 492, 636))
    check_run(state, (second, first), 2, (12, 13, 9, 42, 205, 298, 421, 554))


def check_growth(state, schedule):
    # Once the initial three batches have left, the queues recur each
    # period and all five meters gain the same amount each period.
    start = direct(state, schedule, 3)
    after = direct(state, schedule, 3 + len(schedule))
    later = direct(state, schedule, 3 + 2 * len(schedule))
    assert start[:3] == after[:3] == later[:3]
    for a, b, c in zip(start[3:], after[3:], later[3:]):
        assert b - a == c - b > 0


if __name__ == "__main__":
    hand_example()
    rng = Random(701129)
    periods = set()
    for i in range(360):
        seed = rng.randint(-10**18, 10**18)
        ticks = rng.randrange(64)
        data = generate(seed, ticks)
        inspect_job(data, ticks)
        assert generate(seed, ticks) == data
        state, schedule, _ = data
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        check_run(*data)
        if i < 24:
            check_growth(state, schedule)
        periods.add(len(schedule))
    assert periods == set(range(4, 10))
    print("Hand calculations, 360 random schedules and periodic growth checks passed")
