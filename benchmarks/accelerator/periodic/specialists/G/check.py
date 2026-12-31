"""Compare dolly endpoints with literal steps and independent matrix powers."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("dolly_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def literal(state, schedule, ticks):
    for t in range(ticks):
        out = []
        for row in schedule[t % len(schedule)]:
            total = row[-1]
            for j, value in enumerate(state):
                total += row[j] * value
            out.append(total)
        state = tuple(out)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a*b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def matrix_answer(state, schedule, ticks):
    # Use all schedule rows, including the offsets in homogeneous coordinates.
    n = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = multiply(step, period)
    count, tail = divmod(ticks, len(steps))
    result = identity
    while count:
        if count & 1:
            result = multiply(period, result)
        count >>= 1
        if count:
            period = multiply(period, period)
    for step in steps[:tail]:
        result = multiply(step, result)
    column = tuple((x,) for x in state + (1,))
    return tuple(v[0] for v in multiply(result, column)[:-1])


def verify(state, schedule, ticks, expected):
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(33109)
    limit = 1_000_000
    extremes = ((0, 0, 0, 0), (-limit, limit, limit, -limit),
                (limit, -limit, -limit, limit), (-7, -19, -83, -23))
    small = large = 0
    for i in range(240):
        seed = rng.randint(-10**10, 10**10)
        laps = i % 11
        generated, schedule, _ = workload.generate(seed, 4*laps)
        altered = tuple(rng.randint(-limit, limit) for _ in range(4))
        if i < 8:
            altered = extremes[i % 4]
        for state in (generated, altered):
            for phase in range(4):
                ticks = 4*laps + phase
                expected = literal(state, schedule, ticks)
                assert workload.direct(state, schedule, ticks) == expected
                if i < 8:
                    assert matrix_answer(state, schedule, ticks) == expected
                verify(state, schedule, ticks, expected)
                small += 1
            if i < 4:
                for ticks in range(10**15 - 3, 10**15 + 1):
                    verify(state, schedule, ticks, matrix_answer(state, schedule, ticks))
                    large += 1
    print(f"Passed {small} literal and direct comparisons and {large} long matrix checks.")


if __name__ == "__main__":
    main()
