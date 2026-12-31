"""Compare the local counter loop, a generic simulator and hand readings."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _rotation, direct, generate


def simulate(state, schedule, ticks):
    assert ticks <= 100
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(
            row[-1] + sum(coef * old for coef, old in zip(row, state))
            for row in step
        )
    return state


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and len(schedule) == 4
    for busy, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        sources = list(range(5))
        sources[busy], sources[4] = sources[4], sources[busy]
        for i, row in enumerate(step):
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            assert row[:-1].count(0) == 4 and row[sources[i]] == 1
            if i == busy:
                assert row[-1] == 0
            elif i == 4:
                assert 3 <= row[-1] <= 6
            else:
                assert 1 <= row[-1] <= 2


def hand_case():
    schedule = _rotation(((5, 1, 2, 1), (2, 4, 1, 2), (1, 3, 6, 1), (2, 2, 1, 5)))
    readings = (
        (10, 20, 30, 40, 50),
        (50, 21, 32, 41, 15),
        (52, 15, 33, 43, 25),
        (53, 18, 25, 44, 39),
        (55, 20, 26, 39, 49),
        (49, 21, 28, 40, 60),
        (51, 60, 29, 42, 25),
        (52, 63, 25, 43, 35),
        (54, 65, 26, 35, 48),
    )
    for ticks, expected in enumerate(readings):
        assert simulate(readings[0], schedule, ticks) == expected
        assert direct(readings[0], schedule, ticks) == expected


def main():
    hand_case()
    rng = Random(43219)
    for i in range(240):
        seed = rng.randint(-10**18, 10**18)
        ticks = 4 * rng.randrange(25) + i % 4
        job = generate(seed, ticks)
        validate(job)
        state, schedule, horizon = job
        assert horizon == ticks and job == generate(seed, ticks)
        assert generate(seed, 0) == (state, schedule, 0)
        actual = direct(*job)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == simulate(*job)

        # In twenty ticks every printer visits every position for each phase.
        per_printer = sum(row[-1] for step in schedule for row in step)
        assert direct(state, schedule, 20) == tuple(x + per_printer for x in state)

    # The requested horizon never changes the opening readings or programme.
    for seed in (0, -1, 1 << 150, -(1 << 200)):
        state, schedule, _ = generate(seed, 0)
        for ticks in range(10**15 - 3, 10**15 + 1):
            job = generate(seed, ticks)
            validate(job)
            assert job == (state, schedule, ticks)


if __name__ == "__main__":
    main()
