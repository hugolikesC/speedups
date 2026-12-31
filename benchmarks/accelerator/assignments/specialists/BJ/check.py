"""Compare the guide formulas with literal moves and independent map powers."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("guide_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected the path to workload.py")
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == (
        "left", "right", "shift", "spread", "ramp", "half_width", "left_total", "right_total"
    )
    return workload


def basis():
    return tuple(tuple(int(i == j) for i in range(8)) for j in range(8))


def samples(workload):
    limit = 1_000_000
    rng = Random(5608)
    return (
        (0,) * 8,
        (limit,) * 8,
        (-limit,) * 8,
        (0, 0, limit, -limit, limit, -limit, 5, -5),
        (-17, 17, 0, -2, 1, 17, 109, -37),
        (0, 0, 0, 0, -1, 0, 0, 0),
        *basis(),
        *(workload.generate(seed) for seed in range(8)),
        *(tuple(rng.randint(-limit, limit) for _ in range(8)) for _ in range(12)),
    )


def apply(columns, state):
    return tuple(
        sum(coefficient * value for coefficient, value in zip(row, state))
        for row in zip(*columns)
    )


def composed_answers(workload, states, ticks):
    # The body is linear with no constant term. Read one column per basis
    # vector directly from one literal move, then compose by squaring.
    assert workload.direct((0,) * 8, 1) == (0,) * 8
    power = tuple(workload.direct(column, 1) for column in basis())
    answers = states
    while ticks:
        if ticks & 1:
            answers = tuple(apply(power, state) for state in answers)
        ticks >>= 1
        if ticks:
            power = tuple(apply(power, column) for column in power)
    return answers


def checked_advance(state, ticks):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 8
    assert all(type(value) is int for value in result)
    return result


def main(path):
    workload = load_workload(path)
    states = samples(workload)
    horizons = (*range(18), 23, 24, 25, 31, 32, 33, 63, 64, 65, 97)
    for state in states:
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        for ticks in horizons:
            got = checked_advance(state, ticks)
            want = workload.direct(state, ticks)
            assert got == want, (state, ticks, got, want)

    bound = 10**15
    expected = composed_answers(workload, states, bound)
    for state, want in zip(states, expected):
        # Cross the horizon using zero through five final direct moves.
        # This covers every residue modulo six near the upper boundary.
        for tail in range(6):
            prefix = checked_advance(state, bound - tail)
            got = workload.direct(prefix, tail)
            assert got == want, (state, tail, got, want)
    print(f"Passed {len(states) * len(horizons)} small and {6 * len(states)} long comparisons.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the assigned workload.py path.")
    main(sys.argv[1])
