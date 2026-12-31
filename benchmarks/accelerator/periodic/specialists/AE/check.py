"""Compare the shortcut with direct motion and independent affine powers."""

import importlib.util
import sys
from operator import mul
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_application(path):
    spec = importlib.util.spec_from_file_location("shuttle_application", path)
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    return application


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 100
    for i in range(ticks):
        state = tuple(row[-1] + sum(a * b for a, b in zip(row, state))
                      for row in schedule[i % len(schedule)])
    return state


def verify(state, schedule, ticks, expected):
    got = advance(state, schedule, ticks)
    assert type(got) is tuple and len(got) == len(state)
    assert all(type(v) is int for v in got)
    assert got == expected, (ticks, state, got, expected)


def small(application):
    rng = Random(31214)
    signs = set()
    trials = 0
    for seed in range(-8, 8):
        altered = tuple(rng.randint(-1_000_000, 1_000_000) if j != 3
                        else -rng.randint(1, 1_000_000) for j in range(8))
        for trips in (0, 1, 3, 11):
            for tail in range(8):
                ticks = trips * 8 + tail
                original, schedule, n = application.generate(seed, ticks)
                assert n == ticks
                signs.add((schedule[1][0][-1] > 0, schedule[2][1][-1] > 0))
                for state in (original, altered):
                    result = literal(state, schedule, ticks)
                    assert application.direct(state, schedule, ticks) == result
                    verify(state, schedule, ticks, result)
                    trials += 1
    assert len(signs) == 4

    _, schedule, _ = application.generate(0, 0)
    for state in ((0,) * 8, (1_000_000, -1_000_000) * 4, (-1_000_000, 1_000_000) * 4):
        for ticks in range(17):
            expected = literal(state, schedule, ticks)
            assert application.direct(state, schedule, ticks) == expected
            verify(state, schedule, ticks, expected)
            trials += 1
    return trials


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(map(mul, row, col)) for col in columns) for row in left)


def period_power(schedule, exponent):
    dimension = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(dimension))
                     for i in range(dimension))
    power = identity
    for step in schedule:
        power = multiply(step + (identity[-1],), power)
    result = identity
    while exponent:
        if exponent & 1:
            result = multiply(power, result)
        exponent >>= 1
        if exponent:
            power = multiply(power, power)
    return result


def near_limit(application):
    # Check the entire last period, including both endpoints. Comparing zero
    # and the eight unit vectors covers every column of an affine map.
    limit = 10**15
    trials = 0
    for seed in (-25, 5, 349):
        initial, schedule, _ = application.generate(seed, limit)
        start = limit - len(schedule)
        matrix = period_power(schedule, start // len(schedule))
        basis = tuple(tuple(int(i == j) for j in range(8)) for i in range(8))
        states = (initial, (0,) * 8, (1_000_000, -999_999) * 4) + basis
        for ticks in range(start, limit + 1):
            for state in states:
                vector = state + (1,)
                target = tuple(sum(map(mul, row, vector)) for row in matrix[:-1])
                verify(state, schedule, ticks, target)
                trials += 1
            if ticks < limit:
                step = schedule[ticks % len(schedule)]
                matrix = multiply(step + (matrix[-1],), matrix)
    return trials


if __name__ == "__main__":
    app = load_application(sys.argv[1])
    print("Small comparisons passed", small(app))
    print("Near-limit matrix comparisons passed", near_limit(app))
