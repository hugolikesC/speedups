"""Check every shift boundary, with a separate matrix oracle for long runs."""

import importlib.util
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def stepwise(state, schedule, ticks):
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(row[-1] + sum(a * x for a, x in zip(row, state)) for row in step)
    return state


def multiply(a, b):
    columns = tuple(zip(*b))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in a)


def powered(state, schedule, ticks):
    # Homogeneous coordinates treat the constant offsets as another column.
    d = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    matrices = tuple(step + (identity[-1],) for step in schedule)
    cycle = identity
    for step in matrices:
        cycle = multiply(step, cycle)
    days, tail = divmod(ticks, len(matrices))
    total = identity
    while days:
        if days & 1:
            total = multiply(cycle, total)
        days >>= 1
        if days:
            cycle = multiply(cycle, cycle)
    for step in matrices[:tail]:
        total = multiply(step, total)
    column = tuple((x,) for x in state + (1,))
    result = multiply(total, column)
    assert result[-1] == (1,)
    return tuple(row[0] for row in result[:-1])


def check(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (ticks, state, result, expected)


def main():
    spec = importlib.util.spec_from_file_location("carton_line", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    rng = random.Random(33061)
    for trial in range(252):
        ticks = trial if trial < 12 else 3 * rng.randrange(32) + trial % 3
        seed = rng.randint(-(2**60), 2**60)
        initial, schedule, length = app.generate(seed, ticks)
        assert length == ticks
        altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in initial)
        for state in (initial, altered):
            expected = stepwise(state, schedule, ticks)
            assert app.direct(state, schedule, ticks) == expected
            check(state, schedule, ticks, expected)

    extreme = (1_000_000, -1_000_000) * 3
    zero = (0,) * 6
    for seed in (0, -1, 57):
        initial, schedule, _ = app.generate(seed, 10**15)
        for state in (zero, extreme, initial):
            for ticks in range(10):
                expected = app.direct(state, schedule, ticks)
                assert powered(state, schedule, ticks) == expected
                check(state, schedule, ticks, expected)
            for ticks in (10**15 - 2, 10**15 - 1, 10**15):
                check(state, schedule, ticks, powered(state, schedule, ticks))
    print("Passed 504 short trials, 90 boundary checks and 27 long matrix comparisons.")


if __name__ == "__main__":
    main()
