"""Compare with direct steps and independently composed one-step maps."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def one_step(workload):
    # The origin yields the offset. A unit input adds one column to it.
    d = len(workload.NAMES)
    offset = workload.direct((0,) * d, 1)
    outputs = []
    for j in range(d):
        unit = tuple(int(i == j) for i in range(d))
        outputs.append(workload.direct(unit, 1))
    rows = tuple(tuple(out[i] - value for out in outputs) + (value,)
                 for i, value in enumerate(offset))
    return rows + ((0,) * d + (1,),)


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def power(step, ticks):
    axes = range(len(step))
    result = tuple(tuple(int(i == j) for j in axes) for i in axes)
    while ticks:
        if ticks & 1:
            result = multiply(step, result)
        ticks >>= 1
        if ticks:
            step = multiply(step, step)
    return result


def apply(matrix, state):
    column = tuple((value,) for value in state + (1,))
    result = tuple(row[0] for row in multiply(matrix, column))
    assert result[-1] == 1
    return result[:-1]


def samples(workload):
    yield (1, 4, 16, 1, 2, 15)
    yield (0, 0, 0, 0, 0, 0)
    yield (8, 0, -9, 14, -25, 32)
    yield (8, 0, -9, -1, 0, 1)
    yield (3, -2, 75, 4, 51, -9)
    yield (-1000000, 1000000, -1000000, 1000000, 0, 1)
    yield (1000000, -1000000, 1000000, 0, -1000000, 1)
    rng = Random(32518)
    for seed in range(24):
        yield workload.generate(seed)
        yield tuple(rng.randint(-1000000, 1000000) for _ in range(6))


def verify(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == 6
    assert all(type(v) is int for v in actual)
    assert actual == expected, (state, ticks, actual, expected)


def check(workload):
    assert workload.NAMES == ("sheet_no", "sheets", "front_left", "front_right",
                              "back_left", "back_right")
    horizon = 10**15
    split = 314159265358979
    step = one_step(workload)
    full = power(step, horizon)
    before = power(step, split)
    after = power(step, horizon - split)
    assert multiply(after, before) == full
    small = 0
    long = 0
    for state in samples(workload):
        for ticks in (0, 1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63):
            verify(state, ticks, workload.direct(state, ticks))
            small += 1
        expected = apply(full, state)
        assert apply(after, apply(before, state)) == expected
        verify(state, split, apply(before, state))
        verify(state, horizon, expected)
        long += 1
    print(small, "direct checks and", long, "long composition checks passed")


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("booklet", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
