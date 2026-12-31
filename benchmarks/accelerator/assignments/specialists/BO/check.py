"""Literal checks and independent composition of an affine one-tick map."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("cart_reference", path)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a workload.py path")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.NAMES == (
        "blocks", "next_blocks", "third_blocks", "crates", "next_crates",
        "third_crates", "distance_m", "elapsed_s",
    )
    return module


def step_matrix(module):
    # Recover the constant displacement at zero, then probe the linear
    # columns on unit vectors. A final coordinate of one carries the offset.
    offset = module.direct((0,) * 8, 1)
    columns = []
    for j in range(8):
        unit = tuple(int(i == j) for i in range(8))
        moved = module.direct(unit, 1)
        columns.append(tuple(b - a for a, b in zip(offset, moved)))
    rows = tuple(tuple(row) for row in zip(*columns, offset))
    return rows + ((0,) * 8 + (1,),)


def apply(rows, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in rows)


def compose(left, right):
    columns = tuple(apply(left, column) for column in zip(*right))
    return tuple(zip(*columns))


def power(matrix, n):
    identity = tuple(tuple(int(i == j) for j in range(9)) for i in range(9))
    result = identity
    while n:
        if n & 1:
            result = compose(matrix, result)
        n //= 2
        if n:
            matrix = compose(matrix, matrix)
    return result


def check(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == 8
    assert all(type(x) is int for x in actual)
    assert actual == expected, (state, ticks, expected, actual)


def main(path):
    workload = load_workload(path)
    limit = 1_000_000
    rng = Random(56009)
    states = (
        (0,) * 8, (limit,) * 8, (-limit,) * 8,
        (1, 3, 11, 7, 5, 2, 29, 31),
        (limit, 0, -limit, -7, 2, 5, -limit, limit),
        *(tuple(int(i == j) for i in range(8)) for j in range(8)),
        *(workload.generate(seed) for seed in range(9)),
        *(tuple(rng.randint(-limit, limit) for _ in range(8)) for _ in range(12)),
    )
    short = (*range(13), 29, 30, 31, 62, 63, 64, 98, 99, 100)
    for state in states:
        assert all(type(v) is int and abs(v) <= limit for v in state)
        for ticks in short:
            check(state, ticks, workload.direct(state, ticks))

    # Anchor the composed map at the earliest of three adjacent horizons.
    # Appending a literal one-step map twice covers all circuit phases.
    step = step_matrix(workload)
    maximum = 10**15
    transform = power(step, maximum - 2)
    for ticks in range(maximum - 2, maximum + 1):
        for state in states:
            expected = apply(transform, state + (1,))
            assert expected[-1] == 1
            check(state, ticks, expected[:-1])
        if ticks != maximum:
            transform = compose(step, transform)
    assert transform == power(step, maximum)
    print(f"Passed {len(states)*len(short)} literal cases and {3*len(states)} long cases.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path as the sole argument.")
    main(sys.argv[1])
