"""Compare the fixed formula with literal rows and independently powered maps."""

import importlib.util
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("seat_rows", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def apply(matrix, vector):
    return tuple(sum(x * y for x, y in zip(row, vector)) for row in matrix)


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(apply(columns, row) for row in left)


def power(step, ticks, identity):
    result = identity
    while ticks:
        if ticks & 1:
            result = compose(step, result)
        ticks //= 2
        if ticks:
            step = compose(step, step)
    return result


def verify(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 6
    assert all(type(x) is int for x in result)
    assert result == expected, (state, ticks, result, expected)


def check(workload):
    assert workload.NAMES == (
        "left", "right", "add_left", "add_right", "placed_left", "placed_right",
    )
    basis = tuple(tuple(int(i == j) for j in range(6)) for i in range(6))
    limit = 1000000
    rng = Random(56001)
    states = [
        (0,) * 6,
        (limit,) * 6,
        (-limit,) * 6,
        (limit, -limit, -limit, limit, -limit, limit),
        (1, -4, 0, 0, -8, 10),
        (0, 0, 4, -4, 3, 3),
        (-9, 11, -6, -6, 7, 4),
        *basis,
    ]
    states.extend(workload.generate(seed) for seed in range(8))
    states.extend(tuple(rng.randint(-limit, limit) for _ in range(6)) for _ in range(12))
    small = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 14, 15, 16, 17, 32, 33, 62, 63)
    for state in states:
        for ticks in small:
            verify(state, ticks, workload.direct(state, ticks))

    # This particular step is linear. Read its columns from one literal
    # application to each unit vector without using the pair formula.
    zero = (0,) * 6
    assert workload.direct(zero, 1) == zero
    step = tuple(zip(*(workload.direct(e, 1) for e in basis)))
    horizon = 10**15
    split = horizon // 3
    prefix = power(step, split, basis)
    suffix = power(step, horizon - split, basis)
    previous = power(step, horizon - 1, basis)
    # Two odd runs must combine to the same map as one more literal step
    # after the odd predecessor. Check both parities on all initial states.
    assert compose(suffix, prefix) == compose(step, previous)
    for state in states:
        verify(state, horizon - 1, apply(previous, state))
        verify(state, horizon, apply(suffix, apply(prefix, state)))
    print(f"Passed {len(small) * len(states)} literal and {2 * len(states)} long checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the assigned workload.py path")
    check(load_workload(sys.argv[1]))
