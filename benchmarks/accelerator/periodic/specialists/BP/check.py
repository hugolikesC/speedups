"""Validate the grouped calculation against replay and general matrix powers."""

from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import advance


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, column))
                       for column in columns) for row in left)


def powered(state, schedule, ticks):
    size = len(state) + 1
    unit = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    whole, tail = divmod(ticks, len(schedule))
    period = unit
    for step in schedule:
        period = multiply(step + (unit[-1],), period)
    column = tuple((x,) for x in state + (1,))
    while whole:
        if whole & 1:
            column = multiply(period, column)
        whole >>= 1
        if whole:
            period = multiply(period, period)
    for step in schedule[:tail]:
        column = multiply(step + (unit[-1],), column)
    assert column[-1] == (1,)
    return tuple(row[0] for row in column[:-1])


def compare(reference, state, schedule, ticks):
    expected = reference(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, len(schedule), ticks, actual, expected)


def signed_settings(schedule):
    # Keep both camera positions and the rotation. Vary the coefficients
    # independently to detect accidental use of one camera's settings twice.
    steps = []
    for j, step in enumerate(schedule):
        top = list(step[5])
        side = list(step[6])
        top[0], top[7] = 1_000_000 - 350_000*j, -12*j
        side[2], side[7] = 400_000*j - 1_000_000, 17 - j
        steps.append(step[:5] + (tuple(top), tuple(side)))
    return tuple(steps)


def check(workload):
    rng = Random(330405)
    examples = {}
    for seed in range(256):
        job = workload.generate(seed, rng.randrange(120))
        state, schedule, ticks = job
        examples.setdefault(len(schedule), job)
        compare(workload.direct, *job)
        changed = tuple(rng.randint(-1_000_000, 1_000_000) for _ in state)
        compare(workload.direct, changed, schedule, ticks)
    assert set(examples) == {3, 4, 5, 6}

    extreme = (-1_000_000, 10, 0, 1_000_000, -10, 999_999, -1_000_000)
    for period, (generated, schedule, _) in examples.items():
        signed = signed_settings(schedule)
        # Every prefix across two complete joint rotation/program cycles.
        for ticks in range(10 * period + 1):
            compare(workload.direct, generated, schedule, ticks)
            compare(workload.direct, extreme, schedule, ticks)
            compare(workload.direct, (0,) * 7, schedule, ticks)
            compare(workload.direct, extreme, signed, ticks)
        compare(powered, generated, schedule, 10**15)
        compare(powered, extreme, signed, 10**15 - 1)
    print("Passed generated and altered states, every prefix and eight matrix checks.")


if __name__ == "__main__":
    spec = spec_from_file_location("conveyor_workload", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    check(application)
