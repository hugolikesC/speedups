"""Pass the camera workload module as the sole command-line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def literal(state, schedule, ticks):
    for t in range(ticks):
        new = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for j, old in enumerate(state):
                value += row[j] * old
            new.append(value)
        state = tuple(new)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def matrix_power(state, schedule, ticks):
    """Independent homogeneous matrices in chronological composition order."""
    d = len(state) + 1
    identity = tuple(tuple(int(i == j) for i in range(d)) for j in range(d))
    steps = tuple(rows + (identity[-1],) for rows in schedule)
    block = identity
    for step in steps:
        block = multiply(step, block)
    column = tuple((x,) for x in state + (1,))
    n, tail = divmod(ticks, len(steps))
    while n:
        if n & 1:
            column = multiply(block, column)
        n >>= 1
        if n:
            block = multiply(block, block)
    for step in steps[:tail]:
        column = multiply(step, column)
    assert column[-1] == (1,)
    return tuple(row[0] for row in column[:-1])


def signed_counts(schedule):
    """Keep the camera phases, exercising zero and signed arrivals."""
    counts = (-1_000_000, 0, 1_000_000, -17, 9)
    steps = []
    for i, step in enumerate(schedule):
        destinations = (3, 4, 5) if step[0][-1] else (1, 2)
        events = counts[i % len(counts)]
        steps.append(tuple(row[:-1] + (events,) if j in destinations else row
                           for j, row in enumerate(step)))
    return tuple(steps)


def check(state, schedule, ticks, expected):
    answer = advance(state, schedule, ticks)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (state, schedule, ticks, expected, answer)


def main(app):
    rng = Random(61903)
    distinct = {}
    trials = 0
    for seed in range(-20, 40):
        state, schedule, _ = app.generate(seed, 0)
        period = len(schedule)
        first, final = [i for i, step in enumerate(schedule, 1) if step[0][-1]]
        assert final == period
        distinct[first, period - first] = (state, schedule)
        altered = tuple(rng.randint(-1_000_000, -1) for _ in state)
        signed = signed_counts(schedule)
        for ticks in range(2 * period + 1):
            for start, program in ((state, schedule), (altered, schedule), (altered, signed)):
                expected = literal(start, program, ticks)
                assert app.direct(start, program, ticks) == expected
                check(start, program, ticks, expected)
                trials += 1
        ticks = rng.randrange(3 * period, 12 * period)
        start = tuple(rng.randint(-1_000_000, 1_000_000) for _ in state)
        expected = literal(start, schedule, ticks)
        assert app.direct(start, schedule, ticks) == expected
        assert matrix_power(start, schedule, ticks) == expected
        check(start, schedule, ticks, expected)
        trials += 1

    assert set(distinct) == {(i, j) for i in range(2, 5) for j in range(i + 1, 7)}
    horizon = 10**15
    for state, schedule in distinct.values():
        empty = (0,) * len(state)
        for ticks in range(len(schedule) + 1):
            expected = literal(empty, schedule, ticks)
            assert app.direct(empty, schedule, ticks) == expected
            check(empty, schedule, ticks, expected)
            trials += 1
        check(state, schedule, horizon, matrix_power(state, schedule, horizon))
    extreme = (0, -1_000_000, 1_000_000, -23, -95, -715)
    signed = signed_counts(distinct[4, 6][1])
    for t in (horizon, horizon - 1, horizon - 6, horizon - 7):
        check(extreme, signed, t, matrix_power(extreme, signed, t))
    print(f"Passed {trials} short trials, all nine phase-length pairs and 13 large matrix checks.")


if __name__ == "__main__":
    spec = spec_from_file_location("camera_application", sys.argv[1])
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    main(app)
