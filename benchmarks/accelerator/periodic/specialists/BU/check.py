"""Compare the shuttle reduction with literal dispatches and matrix powers."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def literal(state, schedule, ticks):
    assert ticks <= 64
    index = 0
    for _ in range(ticks):
        step = schedule[index]
        state = tuple(row[-1] + sum(v * x for v, x in zip(row[:-1], state))
                      for row in step)
        index += 1
        if index == len(schedule):
            index = 0
    return state


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column)) for column in columns)
                 for row in left)


def matrix_answer(state, schedule, ticks):
    d = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    period = identity
    for step in schedule:
        period = product(step + (identity[-1],), period)
    rounds, tail = divmod(ticks, len(schedule))
    column = tuple((value,) for value in state + (1,))
    while rounds:
        if rounds & 1:
            column = product(period, column)
        rounds //= 2
        if rounds:
            period = product(period, period)
    for step in schedule[:tail]:
        column = product(step + (identity[-1],), column)
    assert column[-1] == (1,)
    return tuple(row[0] for row in column[:-1])


def verify(job, expected):
    answer = advance(*job)
    assert type(answer) is tuple and len(answer) == 8
    assert all(type(v) is int for v in answer)
    assert answer == expected, (job[0], job[2], expected, answer)


def small(app, job):
    expected = literal(*job)
    assert app.direct(*job) == expected
    verify(job, expected)


def main(path):
    spec = spec_from_file_location("shuttle_example", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    rng = Random(5218)
    for seed in range(-120, 120):
        ticks = rng.randrange(49)
        job = app.generate(seed, ticks)
        small(app, job)
        altered = tuple(rng.randint(-1000000, 1000000) for _ in range(8))
        small(app, (altered, job[1], ticks))

    periods = set()
    for seed in range(4):
        initial, schedule, _ = app.generate(seed, 0)
        size = len(schedule)
        periods.add(size)
        signed = (-1000000, 1000000, -3, 91, -221, -6, 7, -120)
        tied = (-9, -9, -9, -43, 77, 129, -132, -1)
        # Every stopping phase after zero through six full rosters.
        for ticks in range(7 * size):
            small(app, (initial, schedule, ticks))
            small(app, (signed, schedule, ticks))
        for ticks in (0, 1, size, 2 * size + 1, 5 * size - 1):
            small(app, (tied, schedule, ticks))
            small(app, ((0,) * 8, schedule, ticks))

        for state, ticks in ((signed, 10**15), (initial, 10**15 - 1)):
            job = state, schedule, ticks
            verify(job, matrix_answer(*job))
    assert periods == {5, 6, 7, 8}


if __name__ == "__main__":
    main(sys.argv[1])
