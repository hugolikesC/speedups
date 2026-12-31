"""Compare short runs literally and long ones by independent affine powers."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def step_matrix(workload):
    # Recover one step only from its action on zero and the coordinate axes.
    d = len(workload.NAMES)
    origin = workload.direct((0,) * d, 1)
    columns = []
    for i in range(d):
        unit = tuple(int(j == i) for j in range(d))
        point = workload.direct(unit, 1)
        columns.append(tuple(y - b for y, b in zip(point, origin)) + (0,))
    columns.append(origin + (1,))
    return tuple(zip(*columns))


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x*y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def power(matrix, ticks):
    indices = range(len(matrix))
    result = tuple(tuple(int(i == j) for j in indices) for i in indices)
    while ticks:
        if ticks & 1:
            result = product(matrix, result)
        ticks >>= 1
        if ticks:
            matrix = product(matrix, matrix)
    return result


def apply_matrix(matrix, state):
    vector = state + (1,)
    result = tuple(sum(a*b for a, b in zip(row, vector)) for row in matrix)
    assert result[-1] == 1
    return result[:-1]


def compare(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 4
    assert all(type(value) is int for value in result)
    assert result == expected, (state, ticks, result, expected)


def check(workload):
    assert workload.NAMES == ("width", "height", "pixels", "retained_bytes")
    compare((1, 2, -3, 5), 1, (17, 26, 437, 1753))
    compare((1, 2, -3, 5), 2, (33, 50, 1645, 8333))
    states = [
        (0, 0, 0, 0),
        (-8, -12, -21, 8),
        (-1000000, 1000000, 1000000, -1000000),
        (1000000,) * 4,
        (-1000000,) * 4,
        (1, 2, -3, 5),
    ]
    states.extend(workload.generate(seed) for seed in range(8))
    rng = Random(561)
    for _ in range(18):
        states.append(tuple(rng.randint(-1000000, 1000000) for _ in range(4)))
    for state in states:
        for ticks in (*range(32), 63, 64, 65):
            compare(state, ticks, workload.direct(state, ticks))

    # Compose two unequal spans of a quadrillion steps. Neither span is
    # iterated literally. Check the intermediate state and both endpoints.
    step = step_matrix(workload)
    horizon = 10**15
    split = horizon // 3 + 7
    left = power(step, split)
    right = power(step, horizon - split)
    whole = power(step, horizon)
    assert product(right, left) == whole
    for state in states:
        middle = apply_matrix(left, state)
        final = apply_matrix(whole, state)
        compare(state, split, middle)
        compare(middle, horizon - split, final)
        compare(state, horizon, final)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("image_proofs", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    check(app)
