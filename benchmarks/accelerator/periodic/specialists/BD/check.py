"""Compare phase totals with both slot replay and generic affine powers."""

import importlib.util
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import advance


def literal(state, schedule, ticks):
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(a * x for a, x in zip(row, state))
                      for row in step)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column))
                       for column in columns) for row in left)


def powered(state, schedule, ticks):
    # Append a constant coordinate and use the original rows verbatim.
    dim = len(state)
    units = tuple(tuple(int(i == j) for j in range(dim + 1))
                  for i in range(dim + 1))
    steps = tuple(step + (units[-1],) for step in schedule)
    operator = units
    for step in steps:
        operator = multiply(step, operator)
    count, tail = divmod(ticks, len(steps))
    vector = tuple((x,) for x in state + (1,))
    while count:
        if count & 1:
            vector = multiply(operator, vector)
        count >>= 1
        if count:
            operator = multiply(operator, operator)
    for step in steps[:tail]:
        vector = multiply(step, vector)
    assert vector[-1] == (1,)
    return tuple(row[0] for row in vector[:-1])


def check_result(state, schedule, ticks, expected):
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (ticks, state, schedule, actual, expected)


def altered_schedule(schedule, length, rng):
    # Keep all wiring fixed. Vary the signed loads, proofs and ink charges.
    steps = []
    for index in range(length):
        step = [list(row) for row in schedule[index % len(schedule)]]
        for row in step[:2] + step[4:]:
            row[8] = rng.randint(-10**6, 10**6)
        for row in step[4:]:
            row[0] = rng.randint(-10**6, 10**6)
            row[2] = rng.randint(-10**6, 10**6)
        steps.append(tuple(map(tuple, step)))
    return tuple(steps)


def main():
    spec = importlib.util.spec_from_file_location("print_farm", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    rng = Random(817406)
    small = large = 0
    horizon = 10**15
    periods = set()
    extreme = (10**6, -10**6) * 4

    def compare(state, schedule, ticks):
        expected = literal(state, schedule, ticks)
        assert app.direct(state, schedule, ticks) == expected
        check_result(state, schedule, ticks, expected)

    for seed in range(24):
        state, schedule, _ = app.generate(seed, horizon)
        period = len(schedule)
        altered = (-10**6,) + tuple(rng.randint(-10**6, 10**6) for _ in range(7))
        for ticks in range(2 * period + 3):
            compare(state, schedule, ticks)
            compare(altered, schedule, ticks)
            small += 2
        if period not in periods:
            periods.add(period)
            for start in (state, altered):
                check_result(start, schedule, horizon, powered(start, schedule, horizon))
                large += 1
    assert periods == set(range(4, 10))

    for length in range(1, 17):
        _, template, _ = app.generate(-length, 0)
        schedule = altered_schedule(template, length, rng)
        for ticks in range(length + 4):
            compare(extreme, schedule, ticks)
            compare((0,) * 8, schedule, ticks)
            small += 2
        if length in (1, 2, 3, 16):
            for ticks in (horizon - 1, horizon):
                check_result(extreme, schedule, ticks, powered(extreme, schedule, ticks))
                large += 1

    print(f"Passed {small} literal and direct checks and {large} matrix checks")


if __name__ == "__main__":
    main()
