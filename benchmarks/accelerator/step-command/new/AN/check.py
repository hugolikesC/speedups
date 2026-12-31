"""Check ferry assignments by matrix rows and by individual vehicle starts."""

from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for i in range(ticks):
        state = tuple(
            row[-1] + sum(c * v for c, v in zip(row, state))
            for row in schedule[i % len(schedule)]
        )
    return state


def by_vehicle(state, schedule, ticks):
    # Keep physically numbered lanes and tally each pass before loading it.
    free = list(state[:3])
    passes, waiting = state[3:]
    lane = 0
    for i in range(ticks):
        group = i % 4
        seconds = (8, 14, 6, 20)[group]
        for _ in range(schedule[group][3][-1]):
            waiting += free[lane]
            passes += 1
            free[lane] += seconds
        lane = 0 if lane == 2 else lane + 1
    return tuple(free[lane:] + free[:lane]) + (passes, waiting)


def bounded(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def check(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and args == generate(seed, ticks)
    state, schedule, count = args
    bounded(state, 5)
    assert type(count) is int and count == ticks
    assert type(schedule) is tuple and len(schedule) == 4
    for step, seconds in zip(schedule, (8, 14, 6, 20)):
        assert type(step) is tuple and len(step) == 5
        for row in step:
            bounded(row, 6)
        size = step[3][-1]
        assert 1 <= size <= 6 and step[2][-1] == size * seconds
    assert (state, schedule) == generate(seed, 10**15)[:2]
    result = direct(*args)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == generic(*args) == by_vehicle(*args), (seed, ticks)


def main():
    # Six opening cars. The first five parties wait an additional
    # (8+16), 16, (24+30+36), 24 and (30+38) vehicle-seconds.
    trace = (
        (8, 16, 24, 6, 32),
        (16, 24, 24, 8, 56),
        (24, 24, 30, 9, 72),
        (24, 30, 42, 12, 162),
        (30, 42, 44, 13, 186),
        (42, 44, 46, 15, 254),
    )
    for ticks, expected in enumerate(trace):
        assert direct(*generate(0, ticks)) == expected
    for seed in (0, -1, 127, -(1 << 80), 10**30 + 91):
        for ticks in range(13):
            check(seed, ticks)
    rng = Random(919)
    for _ in range(216):
        check(rng.randint(-10**9, 10**9), rng.randint(0, 70))


if __name__ == "__main__":
    main()
