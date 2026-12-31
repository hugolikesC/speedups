"""Compare the feed-line reduction with two small simulators and matrix powers."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load(path):
    spec = spec_from_file_location("provided_feed_line", path)
    assert spec is not None and spec.loader is not None
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    return application


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 100
    for i in range(ticks):
        next_state = []
        for row in schedule[i % len(schedule)]:
            value = row[-1]
            for j, entry in enumerate(state):
                value += entry * row[j]
            next_state.append(value)
        state = tuple(next_state)
    return state


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, column)) for column in columns)
                 for row in left)


def powered(state, schedule, ticks):
    # Independent homogeneous matrices. The last coordinate is always one.
    n = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    transforms = tuple(step + (identity[-1],) for step in schedule)
    power = identity
    for transform in transforms:
        power = product(transform, power)
    count, extra = divmod(ticks, len(transforms))
    combined = identity
    while count:
        if count & 1:
            combined = product(power, combined)
        count >>= 1
        if count:
            power = product(power, power)
    for transform in transforms[:extra]:
        combined = product(transform, combined)
    vector = tuple((x,) for x in state + (1,))
    output = product(combined, vector)
    assert output[-1] == (1,)
    return tuple(row[0] for row in output[:-1])


def changed_doses(schedule, deliveries):
    altered = []
    for step, (grain, premix) in zip(schedule, deliveries):
        rows = list(step)
        rows[0] = rows[0][:-1] + (grain,)
        rows[2] = rows[2][:-1] + (premix,)
        altered.append(tuple(rows))
    return tuple(altered)


def small(application, state, schedule, ticks, known=None):
    expected = literal(state, schedule, ticks)
    if known is not None:
        assert expected == known, (ticks, expected, known)
    assert application.direct(state, schedule, ticks) == expected
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, expected, actual)


def main():
    application = load(sys.argv[1])
    source = application.generate(0, 0)[1]
    signed = changed_doses(source, ((9, 2), (-3, 5), (4, -7)))
    trace = (
        (17, 3, -1, 6, -4, 20),
        (9, 17, 1, 6, -1, 20),
        (-3, 9, 5, 1, 22, 20),
        (4, -3, -2, 1, 9, 42),
        (9, 4, 0, 1, 6, 42),
        (-3, 9, 5, 0, 11, 42),
        (4, -3, -2, 0, 9, 53),
        (9, 4, 0, 0, 6, 53),
        (-3, 9, 5, 0, 10, 53),
        (4, -3, -2, 0, 9, 63),
    )
    for ticks, expected in enumerate(trace):
        small(application, trace[0], signed, ticks, expected)
        assert powered(trace[0], signed, ticks) == expected

    rng = Random(810)
    for trial in range(300):
        ticks = trial if trial <= 100 else rng.randint(0, 100)
        state, schedule, horizon = application.generate(rng.randrange(1 << 32), ticks)
        small(application, state, schedule, horizon)
        altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in state)
        small(application, altered, schedule, ticks)
        doses = tuple((rng.randint(-850, 850), rng.randint(-70, 70)) for _ in schedule)
        small(application, altered, changed_doses(schedule, doses), ticks)

    zeroes = changed_doses(source, ((0, 0),) * 3)
    extremes = (1_000_000, -1_000_000, -84, 0, 39, -1_000_000)
    for n in range(12):
        small(application, (0,) * 6, source, n)
        small(application, extremes, zeroes, n)
    generated = application.generate(19, 10**15)
    for data in (generated[:2], (extremes, signed), ((0,) * 6, zeroes)):
        for ticks in (10**15 - 2, 10**15 - 1, 10**15):
            expected = powered(*data, ticks)
            actual = advance(*data, ticks)
            assert actual == expected and all(type(x) is int for x in actual)
    print("Hand trace, 900 small trials, zero and extreme inputs, and nine large powers passed.")


if __name__ == "__main__":
    main()
