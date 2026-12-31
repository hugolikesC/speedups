"""Verify the discrete meter against simultaneous affine updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def apply_step(state, step):
    return tuple(row[-1] + sum(row[j] * value for j, value in enumerate(state))
                 for row in step)


def generic(state, schedule, ticks):
    for i in range(ticks):
        state = apply_step(state, schedule[i % len(schedule)])
    return state


def check_shape(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(schedule) is tuple and 5 <= len(schedule) <= 10
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def hand_trace():
    # The warm bank rises twice by 6 W then falls three times by 4 W.
    # The cool bank falls twice by 3 W then rises three times by 2 W.
    trace = (
        (40, -4, 26, 2, 0),
        (46, 6, 23, -3, 17250),
        (52, 6, 20, -3, 35250),
        (48, -4, 22, 2, 52750),
        (44, -4, 24, 2, 69750),
        (40, -4, 26, 2, 86250),
        (46, 6, 23, -3, 103500),
    )
    for ticks, target in enumerate(trace):
        job = generate(0, ticks)
        assert job[0] == trace[0] and len(job[1]) == 5
        assert direct(*job) == generic(*job) == target
    first, second = job[1][:2]
    reversed_pair = apply_step(apply_step(trace[0], second), first)
    assert reversed_pair != trace[2]


def check_job(seed, ticks):
    job = generate(seed, ticks)
    check_shape(job)
    start, schedule, count = job
    assert count == ticks and job == generate(seed, ticks)
    assert generate(seed, 10**15) == (start, schedule, 10**15)
    actual = direct(*job)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == generic(*job), (seed, ticks)
    # Resume in the middle of the schedule with accumulated energy intact.
    cut = ticks // 2
    phase = cut % len(schedule)
    rotated = schedule[phase:] + schedule[:phase]
    partial = direct(start, schedule, cut)
    assert direct(partial, rotated, ticks - cut) == actual

    state = start
    for step in schedule:
        old = state
        state = apply_step(old, step)
        warm, wr, cool, cr, energy = state
        assert 40 <= warm <= 210 and 20 <= cool <= 165
        assert abs(wr) <= 48 and abs(cr) <= 40
        assert warm == old[0] + wr and cool == old[2] + cr
        assert energy - old[-1] == 250 * (warm + cool)
    assert state[:4] == start[:4]
    assert direct(start, schedule, 0) == start
    assert direct(start, schedule, len(schedule)) == state
    assert direct(start, schedule, 2 * len(schedule)) == start[:4] + (2 * state[-1],)
    return len(schedule)


def main():
    hand_trace()
    periods = {check_job(seed, 17) for seed in range(-6, 6)}
    assert periods == set(range(5, 11))
    for seed in (10**60, -10**80, 0):
        check_job(seed, 0)
    rng = Random(57261)
    for _ in range(240):
        check_job(rng.randint(-10**12, 10**12), rng.randrange(51))
    print("Hand trace, all six periods, boundary seeds and 240 random jobs passed.")


if __name__ == "__main__":
    main()
