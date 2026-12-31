"""Compare the shortcut with playback, literal steps and homogeneous powers."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("playback_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(state, schedule, ticks):
    assert ticks <= 128
    cursor = 0
    for _ in range(ticks):
        state = tuple(
            row[-1] + sum(row[j] * x for j, x in enumerate(state))
            for row in schedule[cursor]
        )
        cursor += 1
        if cursor == len(schedule):
            cursor = 0
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column)) for column in columns)
                 for row in left)


def powered_transform(schedule, ticks):
    """Use generic affine matrix powers without the playback identities."""
    d = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    matrices = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in matrices:
        period = multiply(step, period)
    blocks, tail = divmod(ticks, len(matrices))
    answer = identity
    while blocks:
        if blocks & 1:
            answer = multiply(period, answer)
        blocks //= 2
        if blocks:
            period = multiply(period, period)
    for step in matrices[:tail]:
        answer = multiply(step, answer)
    return answer


def verify(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and len(result) == 4
    assert all(type(x) is int for x in result)
    assert result == expected, (state, ticks, schedule, result, expected)


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(31735)
    profiles = {}
    small = 0
    for seed in range(64):
        state, schedule, _ = workload.generate(seed, 0)
        key = (schedule[0][2][0], schedule[0][3][1], tuple(step[1][-1] for step in schedule))
        profiles.setdefault(key, seed)
        period = len(schedule)
        altered = tuple(rng.randint(-1000000, 1000000) for _ in state)
        stops = (*range(2 * period + 1), rng.randint(20, 128))
        for ticks in stops:
            job = workload.generate(seed, ticks)
            assert job == (state, schedule, ticks)
            for initial in (state, altered):
                expected = literal(initial, schedule, ticks)
                assert workload.direct(initial, schedule, ticks) == expected
                verify(initial, schedule, ticks, expected)
                small += 1

    assert small >= 440 and len(profiles) == 8
    large = 0
    for seed in profiles.values():
        state, schedule, horizon = workload.generate(seed, 10**15)
        assert horizon == 10**15
        # Compare each possible tail at the upper end of the valid range.
        for offset in range(len(schedule)):
            ticks = horizon - offset
            transform = powered_transform(schedule, ticks)
            for initial in (state, (-1000000, 1000000, -999999, -1000000), (0, 0, 0, 0)):
                column = tuple((x,) for x in (*initial, 1))
                result = multiply(transform, column)
                assert result[-1] == (1,)
                verify(initial, schedule, ticks, tuple(row[0] for row in result[:-1]))
                large += 1

    print("Passed", small, "small checks and", large, "matrix checks on all eight cadences.")


if __name__ == "__main__":
    main()
