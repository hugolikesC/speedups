"""Compare the closed form to literal ticks and independent matrix powers."""

import importlib.util
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import advance


def load_application(path):
    spec = importlib.util.spec_from_file_location("sprite_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(state, schedule, ticks):
    assert ticks <= 160
    for t in range(ticks):
        following = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for i in range(len(state)):
                value += row[i] * state[i]
            following.append(value)
        state = tuple(following)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(
        tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
        for row in left
    )


def powered(state, schedule, ticks):
    # Homogeneous coordinates. No dependence on the acceleration pattern.
    d = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    lifted = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in lifted:
        period = multiply(step, period)
    count, tail = divmod(ticks, len(schedule))
    result = identity
    while count:
        if count & 1:
            result = multiply(period, result)
        count >>= 1
        if count:
            period = multiply(period, period)
    for step in lifted[:tail]:
        result = multiply(step, result)
    vector = state + (1,)
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in result[:-1])


def check_answer(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and len(result) == 6
    assert all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, result, expected)


def main(path):
    app = load_application(path)
    rng = Random(833274)
    for case in range(256):
        seed = rng.randint(-10**12, 10**12)
        ticks = case if case < 32 else 8 * rng.randrange(18) + case % 8
        state, schedule, count = app.generate(seed, ticks)
        assert len(schedule) == 8 and count == ticks
        for i in range(4):
            for j in (2, 3):
                assert schedule[i][j][-1] == -schedule[i + 4][j][-1]
        other = tuple(rng.randint(-1000000, 1000000) for _ in range(6))
        if case < 8:
            other = (0,) * 6
        elif case < 16:
            other = (-1000000, -19, -41, -7, -515, -3)
        elif case < 24:
            other = (1000000, -1000000, 1000000, -1000000, -1000000, 1000000)
        for initial in (state, other):
            expected = literal(initial, schedule, ticks)
            assert app.direct(initial, schedule, ticks) == expected
            check_answer(initial, schedule, ticks, expected)
            if case < 16:
                assert powered(initial, schedule, ticks) == expected

    # Retain arbitrary prior trail sums when resuming at any wingbeat phase.
    state = (-386, 932, -27, 44, -7231, 11)
    _, schedule, _ = app.generate(274, 0)
    for phase in range(8):
        shifted = schedule[phase:] + schedule[:phase]
        for partial in range(8):
            ticks = 48 + partial
            expected = literal(state, shifted, ticks)
            assert app.direct(state, shifted, ticks) == expected
            check_answer(state, shifted, ticks, expected)

    horizon = 10 ** 15
    for skip in range(8):
        ticks = horizon - skip
        generated, schedule, _ = app.generate(-571 + skip, ticks)
        initial = state if skip & 1 else generated
        check_answer(initial, schedule, ticks, powered(initial, schedule, ticks))
    check_answer(state, schedule, horizon, powered(state, schedule, horizon))


if __name__ == "__main__":
    main(sys.argv[1])
