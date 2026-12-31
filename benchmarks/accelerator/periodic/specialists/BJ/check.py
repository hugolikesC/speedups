"""Check weekly accounting against two literal loops and homogeneous powers."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_application(path):
    spec = importlib.util.spec_from_file_location("inventory_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def literal(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        point = state + (1,)
        state = tuple(sum(c * x for c, x in zip(row, point)) for row in schedule[position])
        position += 1
        if position == len(schedule):
            position = 0
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def powered(state, schedule, ticks):
    size = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    matrices = tuple(step + (identity[-1],) for step in schedule)
    week = identity
    for matrix in matrices:
        week = multiply(matrix, week)
    count, tail = divmod(ticks, len(schedule))
    result = identity
    while count:
        if count & 1:
            result = multiply(week, result)
        count >>= 1
        if count:
            week = multiply(week, week)
    for matrix in matrices[:tail]:
        result = multiply(matrix, result)
    point = state + (1,)
    final = tuple(sum(c * x for c, x in zip(row, point)) for row in result)
    assert final[-1] == 1
    return final[:-1]


def verify(app, state, schedule, ticks):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and len(result) == 6 and all(type(x) is int for x in result)
    if ticks <= 125:
        expected = literal(state, schedule, ticks)
        assert app.direct(state, schedule, ticks) == expected
    else:
        expected = powered(state, schedule, ticks)
    assert result == expected, (state, schedule, ticks, expected, result)


def signed_week(schedule, rng):
    # Also perturb the two recorded daily quantities with signed values.
    days = []
    for step in schedule:
        arrival = rng.randint(-1_000_000, 1_000_000)
        picked = rng.randint(-1_000_000, 1_000_000)
        offsets = (arrival, -picked, picked, arrival, 0, arrival)
        days.append(tuple(row[:-1] + (v,) for row, v in zip(step, offsets)))
    return tuple(days)


def check(app):
    rng = Random(7129)
    for seed in (0, 1, 2, 9, -15, 411, 21905, 2**72):
        initial, week, _ = app.generate(seed, 0)
        assert len(week) == 7 and len(initial) == 6
        variant = signed_week(week, rng)
        for blocks in (0, 1, 2, 6, 17):
            for tail in range(7):
                ticks = 7 * blocks + tail
                altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in initial)
                generated = app.generate(seed, ticks)
                assert generated == (initial, week, ticks)
                verify(app, *generated)
                verify(app, altered, week, ticks)
                if blocks == 6:
                    verify(app, altered, variant, ticks)
    initial, week, _ = app.generate(2025, 10**15)
    variant = signed_week(week, rng)
    assert sum(step[0][-1] - step[2][-1] for step in variant) != 0
    signed = (-1_000_000, 999_999, -961, 618, -1000, 12)
    verify(app, initial, week, 10**15)
    verify(app, signed, week, 10**15)
    verify(app, signed, week, 10**15 - 10**15 % 7)
    verify(app, signed, variant, 10**15)
    print("616 small comparisons and four independent matrix checks passed")


if __name__ == "__main__":
    check(load_application(sys.argv[1]))
