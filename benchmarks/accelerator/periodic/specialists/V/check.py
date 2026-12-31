"""Check short printer runs literally and long runs with generic matrix powers."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def apply(matrix, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in matrix)


def compose(outer, inner):
    columns = tuple(zip(*inner))
    return tuple(apply(columns, row) for row in outer)


def matrix_answer(state, schedule, ticks):
    # Homogeneous coordinates let the oracle treat the offsets as a column
    # of an ordinary matrix. No knowledge of the queue or rates is needed.
    width = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
    matrices = tuple(step + (identity[-1],) for step in schedule)
    power = identity
    for step in matrices:
        power = compose(step, power)
    complete, extra = divmod(ticks, len(matrices))
    vector = state + (1,)
    while complete:
        if complete & 1:
            vector = apply(power, vector)
        complete >>= 1
        if complete:
            power = compose(power, power)
    for step in matrices[:extra]:
        vector = apply(step, vector)
    assert vector[-1] == 1
    return vector[:-1]


def check(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (len(schedule), ticks, state, expected, result)


def main():
    spec = spec_from_file_location("printer_application", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    rng = Random(394425)
    examples = {}
    comparisons = 0
    for _ in range(256):
        requested = rng.randint(0, 64)
        state, schedule, ticks = application.generate(rng.randint(-2**60, 2**60), requested)
        assert requested == ticks
        examples.setdefault(len(schedule), (state, schedule))
        altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in state)
        for start in (state, altered):
            check(start, schedule, ticks, application.direct(start, schedule, ticks))
            comparisons += 1

    assert set(examples) == set(range(3, 9))
    signed = (-1_000_000, 1_000_000, 1_000_000, -1_000_000, -41, 103, -9703)
    empty_queue = (-45, 82, -45, 82, -101, -102, -103)
    long_checks = 0
    for length, (state, schedule) in examples.items():
        for start in (state, signed, empty_queue, (0,) * len(state)):
            # Check all phase boundaries over three cycles, then one more
            # tick so the first phase has to print the last phase's arrivals.
            literal = start
            for ticks in range(3 * length + 2):
                expected = application.direct(start, schedule, ticks)
                assert expected == literal
                check(start, schedule, ticks, expected)
                comparisons += 1
                literal = apply(schedule[ticks % length], literal + (1,))
        # Cross-check the independent power oracle on a manageable horizon.
        small = length * 3 + 1
        assert matrix_answer(signed, schedule, small) == application.direct(signed, schedule, small)
        for start in (state, signed):
            horizon = 10**15
            check(start, schedule, horizon, matrix_answer(start, schedule, horizon))
            long_checks += 1
    print(f"Passed {comparisons} direct comparisons and {long_checks} matrix checks at 10**15.")


if __name__ == "__main__":
    main()
