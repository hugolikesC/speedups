"""Literal small cases and an independent homogeneous matrix calculation."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("trolley_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def one_tick(app):
    # The origin gives the translation. Unit probes recover the columns
    # of the linear part without assuming a route length or a rotation.
    d = len(app.NAMES)
    offset = app.direct((0,) * d, 1)
    probes = [app.direct(tuple(int(i == j) for j in range(d)), 1) for i in range(d)]
    rows = tuple(tuple(p[i] - v for p in probes) + (v,) for i, v in enumerate(offset))
    return rows + ((0,) * d + (1,),)


def multiply(matrix, point):
    return tuple(sum(x * y for x, y in zip(row, point)) for row in matrix)


def compose(left, right):
    columns = [multiply(left, col) for col in zip(*right)]
    return tuple(zip(*columns))


def power(matrix, exponent):
    d = len(matrix)
    result = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    while exponent:
        if exponent & 1:
            result = compose(matrix, result)
        exponent //= 2
        if exponent:
            matrix = compose(matrix, matrix)
    return result


def compare(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 8
    assert all(type(value) is int for value in result)
    assert result == expected, (state, ticks, result, expected)


def check(app):
    rng = Random(317284)
    limit = 1000000
    states = [(0,) * 8, (limit,) * 8, (-limit,) * 8, (limit, -limit) * 4,
              (1, 0, 3, 20, 40, 60, 7, 19), (5, -4, -1, 15, 3, -48, -96, 71)]
    states.extend(tuple(rng.randint(-limit, limit) for _ in range(8)) for _ in range(42))
    states.extend(app.generate(seed) for seed in range(12))
    compare(states[4], 2, (3, 1, 0, 60, 20, 40, 8, 107))

    durations = (0, 1, 2, 3, 4, 5, 6, 7, 8, 17, 18, 19, 98, 99, 100)
    for state in states:
        for ticks in durations:
            compare(state, ticks, app.direct(state, ticks))

    # Obtain the last three horizons independently by affine composition.
    # Only the initial probes use the literal step.
    horizon = 10**15
    step = one_tick(app)
    transform = power(step, horizon - 2)
    for ticks in (horizon - 2, horizon - 1, horizon):
        for state in states:
            result = multiply(transform, state + (1,))
            assert result[-1] == 1
            compare(state, ticks, result[:-1])
        if ticks < horizon:
            transform = compose(step, transform)

    # Compose two independently powered portions in chronological order.
    split = horizon // 7
    assert transform == compose(power(step, horizon - split), power(step, split))
    print("Passed", len(states) * len(durations), "literal cases and",
          3 * len(states), "large cases plus hand and composition checks.")


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
