"""Check billing shortcuts against both weekly simulators and matrix powers."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def literal(state, schedule, ticks):
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def matrix_answer(state, schedule, ticks):
    # Append a constant coordinate. Compose whole homogeneous matrices
    # without using the provider dates, rates or odometer identities.
    n = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = multiply(step, period)
    q, r = divmod(ticks, len(steps))
    result = identity
    while q:
        if q & 1:
            result = multiply(period, result)
        q //= 2
        if q:
            period = multiply(period, period)
    for step in steps[:r]:
        result = multiply(step, result)
    vector = tuple((v,) for v in state + (1,))
    answer = multiply(result, vector)
    assert answer[-1] == (1,)
    return tuple(row[0] for row in answer[:-1])


def check_one(state, schedule, ticks, expected):
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected, (state, ticks, actual, expected)


def main():
    spec = spec_from_file_location("billing_workload", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    rng = Random(990128)
    high = 1000000
    trials = 0
    for seed in (0, 1, -1, 5, 917, 2**65 + 17):
        for ticks in range(32):
            state, schedule, count = application.generate(seed, ticks)
            assert ticks == count
            altered = tuple(rng.randrange(-high, high + 1) for _ in state)
            extremes = (-high, high, high, -high, 0)
            for initial in (state, altered, extremes):
                expected = literal(initial, schedule, ticks)
                assert expected == application.direct(initial, schedule, ticks)
                check_one(initial, schedule, ticks, expected)
                trials += 1

    # Cover all final phases at the upper boundary with unrelated initial
    # billing readings and both large positive and negative balances.
    horizon = 10**15
    for offset in range(8):
        state, schedule, ticks = application.generate(offset - 3, horizon - offset)
        initial = (high, -high, 0, -high, high) if offset % 2 else state
        check_one(initial, schedule, ticks, matrix_answer(initial, schedule, ticks))
    initial = (-high, high, high, -high, -high)
    check_one(initial, schedule, horizon, matrix_answer(initial, schedule, horizon))
    print(trials, "simulated cases and nine independent matrix checks passed.")


if __name__ == "__main__":
    main()
