"""Differential and independent matrix checks for the blending shortcut."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def literal(state, schedule, ticks):
    for i in range(ticks):
        next_state = []
        for row in schedule[i % len(schedule)]:
            value = row[-1]
            for j in range(len(state)):
                value += row[j] * state[j]
            next_state.append(value)
        state = tuple(next_state)
    return state


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(
        tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
        for row in left
    )


def powered(state, schedule, ticks):
    # Generic homogeneous matrices, with no assumptions about individual rows.
    n = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    period = identity
    for step in schedule:
        period = product(step + (identity[-1],), period)

    periods, tail = divmod(ticks, len(schedule))
    result = identity
    for bit in bin(periods)[2:]:
        result = product(result, result)
        if bit == "1":
            result = product(period, result)
    for step in schedule[:tail]:
        result = product(step + (identity[-1],), result)
    vector = state + (1,)
    output = tuple(sum(x * y for x, y in zip(row, vector)) for row in result)
    assert output[-1] == 1
    return output[:-1]


def adjust(schedule, values):
    # Keep the structural coefficients and vary the seven feed settings.
    locations = ((0, 0, -1), (0, 1, -1), (1, 0, -1), (1, 1, -1),
                 (2, 1, -1), (3, 0, -1), (3, 5, 1))
    steps = [[list(row) for row in step] for step in schedule]
    for (phase, row, field), value in zip(locations, values):
        steps[phase][row][field] = value
    return tuple(tuple(tuple(row) for row in step) for step in steps)


def verify(state, schedule, ticks, expected):
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, ticks, expected, actual)


def main(path):
    spec = importlib.util.spec_from_file_location("blending", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    rng = Random(23701)
    bound = 1_000_000
    extreme = (-bound, bound, -1, 1, 0, -bound, bound)
    for i in range(64):
        seed = rng.randint(-10**9, 10**9)
        periods = i if i < 4 else rng.randint(2, 17)
        altered = tuple(rng.randint(-bound, bound) for _ in range(7))
        settings = tuple(rng.randint(-bound, bound) for _ in range(7))
        if i == 0:
            altered = extreme
        if i == 1:
            settings = (0,) * 7
        for prefix in range(4):
            ticks = periods * 4 + prefix
            initial, schedule, _ = app.generate(seed, ticks)
            for state, steps in ((initial, schedule), (altered, schedule),
                                 (altered, adjust(schedule, settings))):
                expected = literal(state, steps, ticks)
                assert app.direct(state, steps, ticks) == expected
                verify(state, steps, ticks, expected)
                if i < 4:
                    assert powered(state, steps, ticks) == expected

    # Exercise every prefix near the upper bound without a long replay.
    for ticks in range(10**15 - 3, 10**15 + 1):
        initial, schedule, _ = app.generate(17, ticks)
        for state, steps in ((initial, schedule), (extreme, schedule),
                             (extreme, adjust(schedule, extreme))):
            verify(state, steps, ticks, powered(state, steps, ticks))


if __name__ == "__main__":
    main(sys.argv[1])
