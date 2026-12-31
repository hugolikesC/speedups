"""Compare the ring shortcut with both literal implementations and matrix powers."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = spec_from_file_location("capture_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        old = state
        state = tuple(row[-1] + sum(coef * x for coef, x in zip(row, old))
                      for row in schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column)) for column in columns)
                 for row in left)


def matrix_answer(state, schedule, ticks):
    n = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    steps = [step + (identity[-1],) for step in schedule]
    period = identity
    for step in steps:
        period = multiply(step, period)
    rounds, tail = divmod(ticks, len(steps))
    result = identity
    while rounds:
        if rounds & 1:
            result = multiply(period, result)
        rounds >>= 1
        if rounds:
            period = multiply(period, period)
    for step in steps[:tail]:
        result = multiply(step, result)
    vector = state + (1,)
    return tuple(sum(a*x for a, x in zip(row, vector)) for row in result[:-1])


def compare(app, state, schedule, ticks):
    expected = literal(state, schedule, ticks)
    assert app.direct(state, schedule, ticks) == expected
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def signed_rates(schedule):
    # Retain the same shift and meter rows, changing only the load and rates.
    result = []
    for i, step in enumerate(schedule):
        arrivals = step[0][:-1] + (1_000_000 - i * 240_000,)
        near = -999_999 + i
        far = 738_001 - i * 190_000
        reads = (near, near, far, far, far, 1, 0, 0)
        result.append((arrivals, *step[1:5], reads, step[6]))
    return tuple(result)


def main():
    app = load_workload(sys.argv[1])
    rng = Random(33458)
    samples = {}
    pairs = 0
    for seed in range(24):
        state, schedule, _ = app.generate(seed, 0)
        altered = (-1_000_000, 1_000_000, *(rng.randint(-1_000_000, 1_000_000)
                                             for _ in range(5)))
        n = len(schedule)
        samples.setdefault(n, (state, altered, schedule))
        for complete in (0, 1, 3):
            for tail in range(n):
                t = complete * n + tail
                compare(app, state, schedule, t)
                compare(app, altered, schedule, t)
                pairs += 1
    assert pairs >= 220 and set(samples) == {4, 6, 8}

    large = 0
    for n, (state, altered, schedule) in samples.items():
        # Separate impulses isolate each prehistory correction.
        for index in range(7):
            basis = tuple(-17 if j == index else 0 for j in range(7))
            for t in range(7):
                compare(app, basis, schedule, t)
        signed = signed_rates(schedule)
        for t in range(2 * n + 1):
            compare(app, (0,) * 7, signed, t)
        for start, steps in ((state, schedule), (altered, schedule), (altered, signed)):
            for ticks in (10**15, 10**15 - 1, 10**15 - 5):
                expected = matrix_answer(start, steps, ticks)
                actual = advance(start, steps, ticks)
                assert type(actual) is tuple and all(type(x) is int for x in actual)
                assert actual == expected, (n, start, ticks, actual, expected)
                large += 1
    print(f"Verified {pairs} generated and {pairs} altered runs, impulses and {large} long runs.")


if __name__ == "__main__":
    main()
