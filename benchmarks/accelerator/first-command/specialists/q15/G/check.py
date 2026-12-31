"""Check literal motion and independently compose affine updates."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def apply(rows, vector):
    return tuple(sum(c * x for c, x in zip(row, vector)) for row in rows)


def product(after, before):
    columns = tuple(zip(*before))
    return tuple(apply(columns, row) for row in after)


def independent(state, schedule, ticks):
    transforms = tuple(rows + ((0, 0, 0, 0, 1),) for rows in schedule)
    cycle = transforms[0]
    for matrix in transforms[1:]:
        cycle = product(matrix, cycle)
    vector = state + (1,)
    periods, tail = divmod(ticks, len(transforms))
    while periods:
        if periods & 1:
            vector = apply(cycle, vector)
        periods >>= 1
        if periods:
            cycle = product(cycle, cycle)
    for matrix in transforms[:tail]:
        vector = apply(matrix, vector)
    assert vector[-1] == 1
    return vector[:-1]


def check(workload):
    turns = set()
    for seed in range(24):
        for ticks in range(33):
            state, schedule, steps = workload.generate(seed, ticks)
            turns.add(schedule[1][1][2] > 0)
            result = solve(state, schedule, steps)
            assert type(result) is tuple and len(result) == 4
            assert all(type(x) is int for x in result)
            assert result == workload.direct(state, schedule, steps)
            if ticks % 8 == 0:
                assert result[:3] == state[:3]
            if ticks % 2:
                assert result[2] == 0
            if ticks:
                assert result[3] > previous
            previous = result[3]
    assert turns == {False, True}

    for seed in (0, 5, 12, 23):
        for tail in range(8):
            args = workload.generate(seed, 10**15 - 8 + tail)
            expected = independent(*args)
            assert solve(*args) == expected
            assert expected[3] > 2**53
        args = workload.generate(seed, 10**15)
        assert solve(*args) == independent(*args)


if __name__ == "__main__":
    filename, = sys.argv[1:]
    spec = importlib.util.spec_from_file_location("workload", filename)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
