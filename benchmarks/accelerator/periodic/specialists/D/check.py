"""Compare the specialist with the application, literal steps and matrix powers."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("given_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(state, schedule, ticks):
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(x * c for x, c in zip(state, row)) for row in step)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def powered(state, schedule, ticks):
    """Generic affine oracle with one extra coordinate fixed at one."""
    width = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = multiply(step, period)
    q, tail = divmod(ticks, len(schedule))
    result = identity
    while q:
        if q & 1:
            result = multiply(period, result)
        q >>= 1
        if q:
            period = multiply(period, period)
    for step in steps[:tail]:
        result = multiply(step, result)
    vector = multiply(result, tuple((x,) for x in state + (1,)))
    assert vector[-1] == (1,)
    return tuple(cell[0] for cell in vector[:-1])


def compare(job, expected):
    result = advance(*job)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (job, expected, result)


def small(app, job):
    expected = literal(*job)
    assert app.direct(*job) == expected
    compare(job, expected)


def signed_week(week, rng):
    # Keep the collection flags and tray rules, replace only daily arrivals.
    return tuple(tuple(row[:-1] + (rng.randint(-10**6, 10**6),) if i < 4 else row
                       for i, row in enumerate(step)) for step in week)


def main():
    app = load_workload(sys.argv[1])
    rng = Random(33107)
    for i in range(250):
        ticks = i if i < 15 else 5 * rng.randrange(14) + i % 5
        job = app.generate(rng.randrange(-10**9, 10**9), ticks)
        small(app, job)
        state, week, _ = job
        altered = tuple(rng.randint(-10**6, 10**6) for _ in state)
        small(app, (altered, week, ticks))
        if i < 25:
            small(app, (altered, signed_week(week, rng), ticks))
        if i < 10:
            assert powered(*job) == literal(*job)

    signed = (-10**6, 0, 10**6, -37, 350, -829)
    for ticks in range(11):
        small(app, ((0,) * 6, week, ticks))
        small(app, (signed, week, ticks))

    for tail in range(5):
        ticks = 10**15 - tail
        job = app.generate(567 + tail, ticks)
        compare(job, powered(*job))
        altered_job = (signed, signed_week(job[1], rng), ticks)
        compare(altered_job, powered(*altered_job))
    print("Passed 547 direct and literal comparisons and 10 large matrix checks")


if __name__ == "__main__":
    main()
