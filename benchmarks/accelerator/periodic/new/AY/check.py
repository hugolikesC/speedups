"""Independent simultaneous updates and accounting checks."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import _slot, direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 100
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        following = []
        for row in step:
            total = row[-1]
            for j, value in enumerate(state):
                total += row[j] * value
            following.append(total)
        state = tuple(following)
    return state


def validate(job, requested):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and ticks == requested
    assert type(state) is tuple and len(state) == 8
    assert all(type(v) is int and 0 <= v <= 1000000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 6
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1000000 for c in row)
        assert step[0][-1] > 0 and step[1][-1] > 0
        assert step[5][0] == int(i in (0, 2, 4))
        assert step[6][2] == int(i in (1, 4))


def hand_example():
    state = (4, 3, 2, 5, 7, 0, 0, 0)
    plan = (
        (6, 4, 1, 0), (8, 2, 0, 1), (5, 3, 1, 0),
        (7, 4, 0, 0), (4, 5, 1, 1), (9, 2, 0, 0),
    )
    schedule = tuple(_slot(*slot) for slot in plan)
    # Twelve portions wait through the first interval. Nine plates leave
    # and nine boxes remain on the shelf until three more join them.
    expected = (
        state,
        (6, 4, 3, 0, 9, 9, 0, 60),
        (8, 2, 4, 6, 0, 9, 12, 105),
        (5, 3, 2, 0, 4, 23, 12, 135),
        (7, 4, 3, 5, 6, 23, 12, 155),
        (4, 5, 4, 0, 0, 35, 21, 210),
        (9, 2, 5, 4, 4, 35, 21, 210),
        (6, 4, 2, 0, 9, 48, 21, 250),
    )
    for ticks, result in enumerate(expected):
        assert direct(state, schedule, ticks) == result
        assert generic(state, schedule, ticks) == result


def check_balance(state, schedule, ticks, result):
    plates = state[0] + state[3] + state[5]
    boxes = state[1] + state[2] + state[4] + state[6]
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        plates += step[0][-1]
        boxes += step[1][-1]
    assert plates == result[0] + result[3] + result[5]
    assert boxes == result[1] + result[2] + result[4] + result[6]


def main():
    hand_example()
    rng = Random(9431)
    for trial in range(240):
        seed = rng.randint(-10**15, 10**15)
        ticks = trial if trial < 13 else rng.randrange(97)
        job = generate(seed, ticks)
        validate(job, ticks)
        assert job == generate(seed, ticks)
        state, schedule, _ = job
        assert job[:2] == generate(seed, 10**15)[:2]
        actual = direct(*job)
        assert type(actual) is tuple and all(type(v) is int and v >= 0 for v in actual)
        assert actual == generic(*job), (seed, ticks)
        check_balance(state, schedule, ticks, actual)
        cut = rng.randint(0, ticks)
        phase = cut % len(schedule)
        shifted = schedule[phase:] + schedule[:phase]
        assert direct(direct(state, schedule, cut), shifted, ticks - cut) == actual

    for seed in (0, -1, 1, 2**140 + 19, -(2**175 + 7)):
        job = generate(seed, 10**15)
        validate(job, 10**15)
        state, schedule, _ = job
        a = generic(state, schedule, 6)
        b = generic(a, schedule, 6)
        c = generic(b, schedule, 6)
        assert a[:5] == b[:5] == c[:5]
        assert all(c[i] - b[i] == b[i] - a[i] for i in (5, 6, 7))


if __name__ == "__main__":
    main()
