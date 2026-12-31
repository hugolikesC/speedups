"""Validate the carousel program and compare two exact short simulations."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    index = 0
    for _ in range(ticks):
        old = state + (1,)
        state = tuple(
            sum(c * x for c, x in zip(row, old, strict=True))
            for row in schedule[index]
        )
        index += 1
        if index == len(schedule):
            index = 0
    return state


def vector(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in values)


def validate(seed, ticks):
    instance = generate(seed, ticks)
    assert type(instance) is tuple and len(instance) == 3
    state, schedule, duration = instance
    assert type(duration) is int and duration == ticks
    assert instance == generate(seed, ticks)
    assert generate(seed, 0) == (state, schedule, 0)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    vector(state, 6)
    assert all(1 <= x <= 8 for x in state[:3]) and state[3:] == (0, 0, 0)
    assert type(schedule) is tuple and 4 <= len(schedule) <= 7
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == 6
        for row in step:
            vector(row, 7)
        assert 1 <= step[2][-1] <= 8
        seconds = step[5][-1]
        assert step[4][:3] == (seconds,) * 3
        if i == 0:
            assert 15 <= seconds <= 22
        else:
            assert 5 <= seconds <= 12
    return instance


def compare(state, schedule, ticks):
    assert 0 <= ticks <= 64
    actual = direct(state, schedule, ticks)
    vector(actual, 6)
    expected = generic(state, schedule, ticks)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def hand_example():
    # Arrivals are 3, 5, 6, 8. Dwell times are 15, 7, 9, 6 seconds.
    schedule = tuple(
        (
            (0, 1, 0, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, count),
            (1, 0, 0, 1, 0, 0, 0),
            (time, time, time, 0, 1, 0, 0),
            (0, 0, 0, 0, 0, 1, time),
        )
        for count, time in ((3, 15), (5, 7), (6, 9), (8, 6))
    )
    # The fifth interval repeats the first setting with 19 bins on board.
    states = (
        (2, 4, 1, 0, 0, 0),
        (4, 1, 3, 2, 105, 15),
        (1, 3, 5, 6, 161, 22),
        (3, 5, 6, 7, 242, 31),
        (5, 6, 8, 10, 326, 37),
        (6, 8, 3, 15, 611, 52),
    )
    for ticks, answer in enumerate(states):
        assert direct(states[0], schedule, ticks) == answer
        assert generic(states[0], schedule, ticks) == answer


def main():
    hand_example()
    rng = Random(6047)
    periods = set()
    for _ in range(240):
        state, schedule, ticks = validate(rng.getrandbits(48), rng.getrandbits(6))
        compare(state, schedule, ticks)
        period = len(schedule)
        if period not in periods:
            for duration in range(2 * period + 1):
                compare(state, schedule, duration)
            periods.add(period)
    assert periods == {4, 5, 6, 7}
    for seed in (None, 0, -1, -(10**24), 10**30 + 17):
        compare(*validate(seed, 37))
    print("Passed 240 random comparisons, all period boundaries and the manual trace.")


if __name__ == "__main__":
    main()
