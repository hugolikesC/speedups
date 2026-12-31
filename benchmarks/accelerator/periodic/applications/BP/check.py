"""Compare the conveyor loop with independent simultaneous row evaluation."""

from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        state = tuple(
            row[-1] + sum(row[j] * state[j] for j in range(len(state)))
            for row in schedule[phase]
        )
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def vector(fields, size):
    assert type(fields) is tuple and len(fields) == size
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in fields)


def verify(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3
    state, schedule, horizon = job
    assert type(horizon) is int and horizon == ticks
    assert generate(seed, ticks) == job
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    vector(state, 7)
    assert len(set(state[:5])) == 5 and all(2 <= x <= 21 for x in state[:5])
    assert state[5:] == (0, 0)
    assert type(schedule) is tuple and 3 <= len(schedule) <= 6
    for phase, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            vector(row, 8)
        top, side = step[5][0], step[6][2]
        assert 1 <= top <= 5 and 1 <= side <= 5
        if phase == 0:
            assert top == side == 1
        elif phase == 1:
            assert top > 1 and side == 1
        elif phase == 2:
            assert side > 1 and top == 1
        else:
            assert top > 1 and side > 1
        after = evaluate(state, (step,), 1)
        calibration = int(phase == 0)
        assert after == (state[4], *state[:4],
                         state[0] * top + calibration, state[2] * side + calibration)
    actual = direct(*job)
    vector(actual, 7)
    assert actual == evaluate(*job), (seed, ticks, actual)
    return len(schedule)


def hand_example():
    # The first move records 2 + 1 top images and 10 + 1 side images.
    # The next move sees 18 and 6 parts, adding 54 and 6 images.
    expected = (
        (2, 6, 10, 14, 18, 0, 0),
        (18, 2, 6, 10, 14, 3, 11),
        (14, 18, 2, 6, 10, 57, 17),
        (10, 14, 18, 2, 6, 71, 21),
        (6, 10, 14, 18, 2, 82, 40),
        (2, 6, 10, 14, 18, 100, 54),
    )
    shift = tuple(tuple(int(i == j) for j in range(8)) for i in (4, 0, 1, 2, 3))
    schedule = (
        shift + ((1, 0, 0, 0, 0, 1, 0, 1), (0, 0, 1, 0, 0, 0, 1, 1)),
        shift + ((3, 0, 0, 0, 0, 1, 0, 0), (0, 0, 1, 0, 0, 0, 1, 0)),
        shift + ((1, 0, 0, 0, 0, 1, 0, 0), (0, 0, 2, 0, 0, 0, 1, 0)),
    )
    for ticks, answer in enumerate(expected):
        assert direct(expected[0], schedule, ticks) == answer
        assert evaluate(expected[0], schedule, ticks) == answer
    assert direct(expected[0], schedule[::-1], 3) != expected[3]


if __name__ == "__main__":
    hand_example()
    rng = Random(290726)
    periods = set()
    for _ in range(256):
        seed = rng.randint(-(1 << 90), 1 << 90)
        periods.add(verify(seed, rng.randrange(65)))
    assert periods == {3, 4, 5, 6}
    for seed in (0, 1, -1, 2**500 + 81):
        period = verify(seed, 0)
        for ticks in (1, period - 1, period, period + 1, 2 * period):
            verify(seed, ticks)
    print("Passed the hand example, 256 random jobs and period boundary checks.")
