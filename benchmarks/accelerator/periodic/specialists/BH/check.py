"""Compare the rack formula with direct play and independent affine powers."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        output = []
        for row in schedule[phase]:
            value = row[-1]
            for j, x in enumerate(state):
                value += row[j] * x
            output.append(value)
        state = tuple(output)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def apply(matrix, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in matrix)


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(apply(columns, row) for row in left)


def powered(state, schedule, ticks):
    # Append a constant coordinate to represent each supplied affine step.
    n = len(state) + 1
    unit = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    steps = tuple(step + (unit[-1],) for step in schedule)
    full = unit
    for step in steps:
        full = multiply(step, full)
    count, remaining = divmod(ticks, len(steps))
    vector = state + (1,)
    while count:
        if count & 1:
            vector = apply(full, vector)
        count >>= 1
        if count:
            full = multiply(full, full)
    for step in steps[:remaining]:
        vector = apply(step, vector)
    assert vector[-1] == 1
    return vector[:-1]


def verify(application, state, schedule, ticks):
    assert 0 <= ticks < 256
    want = simulate(state, schedule, ticks)
    assert application.direct(state, schedule, ticks) == want
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == want, (state, ticks, actual, want)
    assert sum(actual[3:6]) - sum(state[3:6]) == sum(actual[6:]) - sum(state[6:])


def main(path):
    spec = spec_from_file_location("rack_application", path)
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    rng = Random(537906)
    for seed in range(-6, 6):
        for ticks in range(24):
            state, schedule, n = application.generate(seed, ticks)
            verify(application, state, schedule, n)
            altered = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(8))
            verify(application, altered, schedule, n)
            if seed == 0:
                assert powered(altered, schedule, n) == simulate(altered, schedule, n)

    # Zero and negative durations test the algebra independently of the
    # generator's positive durations. The same two coefficients occur twice.
    signed = tuple(application._step(u, v) for u, v in (
        (-1_000_000, 17), (0, -8), (55, 0), (1, 1_000_000)
    ))
    extremes = (-1_000_000, 0, 1_000_000, 4, -3, 7, -11, 31)
    for t in range(36, 48):
        verify(application, extremes, signed, t)
        verify(application, (0,) * 8, signed, t)
    for index in range(8):
        unit = tuple(int(i == index) for i in range(8))
        for t in range(12):
            verify(application, unit, signed, t)

    # Twelve adjacent giant horizons cover all combined rotation phases.
    for i in range(12):
        state, schedule, t = application.generate(42 + i, 10**15 - i)
        for start, steps in ((state, schedule), (extremes, signed)):
            result = advance(start, steps, t)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == powered(start, steps, t)
    print("Passed 576 small generated and altered inputs, 120 extra cases and 24 large power comparisons")


if __name__ == "__main__":
    main(sys.argv[1])
