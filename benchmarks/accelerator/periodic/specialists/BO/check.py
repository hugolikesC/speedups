"""Check the specialist against literal rows, the application and matrix powers."""

import importlib.util
from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_application(path):
    spec = importlib.util.spec_from_file_location("arm_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 64
    for step in islice(cycle(schedule), ticks):
        values = []
        for row in step:
            value = row[-1]
            for j, old in enumerate(state):
                value += row[j] * old
            values.append(value)
        state = tuple(values)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x*y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def powered_map(schedule, ticks):
    # Independent full affine operator, without any pose or symmetry formulas.
    d = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = multiply(step, period)
    cycles, tail = divmod(ticks, len(steps))
    result = identity
    while cycles:
        if cycles & 1:
            result = multiply(period, result)
        cycles //= 2
        if cycles:
            period = multiply(period, period)
    for step in steps[:tail]:
        result = multiply(step, result)
    return result


def apply_matrix(matrix, state):
    column = tuple((x,) for x in state + (1,))
    result = multiply(matrix, column)
    assert result[-1] == (1,)
    return tuple(row[0] for row in result[:-1])


def check_result(state, schedule, ticks, expected):
    answer = advance(state, schedule, ticks)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (state, schedule, ticks, expected, answer)


def small(app, state, schedule, ticks):
    expected = literal(state, schedule, ticks)
    assert app.direct(state, schedule, ticks) == expected
    check_result(state, schedule, ticks, expected)


def main(app):
    rng = Random(17049)
    for i in range(256):
        seed = rng.randrange(-2**96, 2**96)
        ticks = i % 64
        generated = app.generate(seed, ticks)
        small(app, *generated)
        altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in generated[0])
        small(app, altered, generated[1], ticks)
        assert generated == app.generate(seed, ticks)

    # Exercise every prefix before and after a full return to the same pose.
    zero = (0,) * 6
    units = tuple(tuple(int(i == j) for j in range(6)) for i in range(6))
    limits = (-1_000_000, 1_000_000, 1_000_000, -999999, -1_000_000, 999999)
    collapsed = (-17, 21, -17, 21, 805, -901)
    for seed in (0, -1, 1 << 16, 1 << 24, 2**180 + 37):
        initial, schedule, _ = app.generate(seed, 0)
        for ticks in range(17):
            for state in units + (initial, zero, limits, collapsed):
                small(app, state, schedule, ticks)

    # Check the independent matrix calculation itself on short horizons.
    # Only this reference and the specialist receive long horizons.
    for seed in (0, -34708153):
        initial, schedule, _ = app.generate(seed, 10**15)
        for tail in range(8):
            tiny = 24 + tail
            short = powered_map(schedule, tiny)
            ticks = 10**15 - tail
            long = powered_map(schedule, ticks)
            for state in units + (initial, zero, limits, collapsed):
                assert apply_matrix(short, state) == literal(state, schedule, tiny)
                check_result(state, schedule, ticks, apply_matrix(long, state))
    print("Passed 512 generated and altered trials, every prefix and 160 long cases.")


if __name__ == "__main__":
    main(load_application(sys.argv[1]))
