"""Check the cutoff calculation against literal runs and matrix powers."""

import importlib.util
from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("press", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def literal_states(state, schedule, last):
    yield state
    for step in islice(cycle(schedule), last):
        state = tuple(row[-1] + sum(a * b for a, b in zip(row, state))
                      for row in step)
        yield state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def by_powers(state, schedule, ticks):
    # Homogeneous column vector. Compose in chronological order.
    size = len(state) + 1
    unit = tuple(tuple(int(i == j) for i in range(size)) for j in range(size))
    period = unit
    for step in schedule:
        period = multiply(step + (unit[-1],), period)
    column = tuple((value,) for value in state + (1,))
    remaining, prefix = divmod(ticks, len(schedule))
    while remaining:
        if remaining & 1:
            column = multiply(period, column)
        remaining >>= 1
        if remaining:
            period = multiply(period, period)
    for step in schedule[:prefix]:
        column = multiply(step + (unit[-1],), column)
    assert column[-1] == (1,)
    return tuple(row[0] for row in column[:-1])


def compare(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def check(app):
    rng = Random(93471)
    seen = set()
    trials = 0
    for i in range(240):
        seed = rng.randint(-10**12, 10**12)
        horizon = rng.randint(24, 72)
        state, schedule, ticks = app.generate(seed, horizon)
        period = len(schedule)
        altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in state)
        if i % 8 == 0:
            altered = (0,) * len(state)
        elif i % 8 == 1:
            altered = (-1_000_000, 1_000_000, -1, 0, -1_000_000)
        elif i % 8 == 2:
            altered = tuple(-value for value in state)
        for opening in (state, altered):
            for t, expected in enumerate(literal_states(opening, schedule, ticks)):
                if t <= 2 * period or t == ticks:
                    assert app.direct(opening, schedule, t) == expected
                    compare(opening, schedule, t, expected)
                    trials += 1

        if period not in seen:
            seen.add(period)
            assert by_powers(state, schedule, ticks) == app.direct(state, schedule, ticks)
            for opening, t in ((state, 10**15), ((-9, -7, 2, -4, 0), 10**15 - 1)):
                compare(opening, schedule, t, by_powers(opening, schedule, t))
    assert seen == {2, 3, 4, 5, 6, 7, 8, 10}
    print("Literal and direct comparisons", trials)
    print("Large matrix comparisons", len(seen) * 2)


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
