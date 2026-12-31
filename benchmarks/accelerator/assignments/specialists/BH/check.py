"""Compare literal rows and independently composed one-row affine maps."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import advance


def load_workload(path):
    spec = spec_from_file_location("panel_counter", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def one_step(app):
    # Probe the supplied literal loop for the columns of a homogeneous map.
    d = len(app.NAMES)
    bias = app.direct((0,) * d, 1)
    columns = []
    for j in range(d):
        unit = tuple(int(i == j) for i in range(d))
        values = app.direct(unit, 1)
        columns.append(tuple(x - b for x, b in zip(values, bias)) + (0,))
    columns.append(bias + (1,))
    return tuple(zip(*columns))


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in after)


def power(step, count):
    d = len(step)
    result = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    while count:
        if count & 1:
            result = compose(step, result)
        count //= 2
        if count:
            step = compose(step, step)
    return result


def project(matrix, state):
    point = state + (1,)
    result = tuple(sum(x * y for x, y in zip(row, point)) for row in matrix)
    assert result[-1] == 1
    return result[:-1]


def verify(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == len(state)
    assert all(type(v) is int for v in actual)
    assert actual == expected, (state, ticks, actual, expected)


def check(app):
    assert app.NAMES == ("panel", "border", "add_now", "add_next", "formed", "rows")
    limit = 1000000
    states = [
        (0,) * 6,
        (limit,) * 6,
        (-limit,) * 6,
        (0, -2, limit, -limit, 7, 9),
        (11, 4, -8, 3, -limit, 0),
        (-1, limit, 0, 13, -31, -1),
    ]
    states.extend(app.generate(seed) for seed in range(-10, 10))
    rng = Random(2485)
    states.extend(tuple(rng.randint(-limit, limit) for _ in range(6)) for _ in range(32))
    for state in states:
        for ticks in (0, 1, 2, 3, 4, 5, 6, 7, 30, 31, 62, 63):
            verify(state, ticks, app.direct(state, ticks))

    # Split into two independently powered maps at an odd row. Their
    # product must project to the same full tuple for both final parities.
    step = one_step(app)
    split = 10**15 // 3
    prefix = power(step, split)
    for ticks in (10**15 - 1, 10**15):
        suffix = power(step, ticks - split)
        combined = compose(suffix, prefix)
        assert combined == power(step, ticks)
        for state in states:
            verify(state, ticks, project(combined, state))


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
