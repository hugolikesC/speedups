"""Compare short replays and independently composed long schedules."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import advance


def load(path):
    spec = importlib.util.spec_from_file_location("assigned_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


UNIT = tuple(tuple(int(i == j) for i in range(6)) for j in range(6))


def apply_columns(columns, state):
    return tuple(sum(a * b for a, b in zip(row, state)) for row in zip(*columns))


def compose(after, before):
    return tuple(apply_columns(after, column) for column in before)


def power(step, ticks):
    result = UNIT
    while ticks:
        if ticks & 1:
            result = compose(step, result)
        ticks >>= 1
        if ticks:
            step = compose(step, step)
    return result


def verify(state, ticks, expected):
    answer = advance(state, ticks)
    assert type(answer) is tuple and len(answer) == 6
    assert all(type(value) is int for value in answer)
    assert answer == expected, (state, ticks, answer, expected)


def check(workload):
    assert workload.NAMES == ("loading", "staged", "next_wave", "following_wave",
                              "shipped", "carton_minutes")
    limit = 1_000_000
    states = list(UNIT)
    states.extend([
        (0,) * 6,
        (limit,) * 6,
        (-limit,) * 6,
        (limit, -limit, -limit, limit, 77, -130),
        (31, 7, 0, 0, -180, 920),
        (-3, 8, 7, 7, 17, -5),
    ])
    states.extend(workload.generate(seed) for seed in range(12))
    rng = Random(78293)
    states.extend(tuple(rng.randint(-limit, limit) for _ in UNIT) for _ in range(16))
    small = (0, 1, 2, 3, 4, 5, 6, 7, 16, 17, 62, 63)
    for state in states:
        for ticks in small:
            verify(state, ticks, workload.direct(state, ticks))

    # The fixed step is linear. Obtain each column from a single literal tick.
    zero = (0,) * 6
    assert workload.direct(zero, 1) == zero
    step = tuple(workload.direct(column, 1) for column in UNIT)
    horizon = 10**15
    split = horizon // 3
    prefix = power(step, split)
    suffix = power(step, horizon - split)
    whole = compose(suffix, prefix)
    odd = power(step, horizon - 1)
    assert compose(step, odd) == whole
    for state in states:
        verify(state, split, apply_columns(prefix, state))
        verify(state, horizon - 1, apply_columns(odd, state))
        verify(state, horizon, apply_columns(whole, state))
    print(f"{len(states) * len(small)} literal checks and {3 * len(states)} long checks")


if __name__ == "__main__":
    check(load(sys.argv[1]))
