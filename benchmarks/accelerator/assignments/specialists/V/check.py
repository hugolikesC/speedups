"""Compare short runs literally and long runs by linear composition."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("press_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected the assigned workload file")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def apply_columns(columns, state):
    return tuple(sum(a * b for a, b in zip(row, state)) for row in zip(*columns))


def compose(after, before):
    return tuple(apply_columns(after, column) for column in before)


def check_answer(state, ticks, expected):
    got = advance(state, ticks)
    assert type(got) is tuple and len(got) == 7 and all(type(x) is int for x in got)
    assert got == expected, (state, ticks, got, expected)


def check(workload):
    assert workload.NAMES == (
        "bundles", "rejects", "next_bundles", "next_rejects",
        "last_run", "printed", "packed",
    )
    zero = (0,) * 7
    basis = tuple(tuple(int(i == j) for i in range(7)) for j in range(7))
    states = [
        zero, *basis,
        (0, 31, 0, -31, 39, 21, 62),
        (1, -25, -1, 25, 432, -800, 810),
        (-9, 8, -9, 8, 7, 6, -5),
        (1_000_000,) * 7,
        (-1_000_000,) * 7,
        (1_000_000, -1_000_000, -1_000_000, 1_000_000, 11, 17, -71),
    ]
    states.extend(workload.generate(seed) for seed in (-7, 0, 1, 2, 3, 30, 31, 62, 63, 64))
    rng = Random(6419)
    states.extend(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(7)) for _ in range(16))
    durations = (0, 1, 2, 3, 4, 5, 6, 7, 8, 15, 16, 17, 31, 32, 33, 62, 63, 64)
    assert len(set(states)) * len(durations) >= 260
    for state in states:
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        for ticks in durations:
            check_answer(state, ticks, workload.direct(state, ticks))

    # The fixed step is linear. Its responses to the unit vectors give
    # the columns of the map without using the pair-counting shortcut.
    assert workload.direct(zero, 1) == zero
    step = tuple(workload.direct(unit, 1) for unit in basis)
    horizon = 10**15
    third, tail = divmod(horizon, 3)
    assert tail == 1
    block = basis
    for bit in bin(third)[2:]:
        block = compose(block, block)
        if bit == "1":
            block = compose(step, block)
    for state in states:
        current = state
        for part in (1, 2, 3):
            current = apply_columns(block, current)
            check_answer(state, part * third, current)
        check_answer(state, horizon, apply_columns(step, current))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("pass the path to workload.py")
    check(load_workload(sys.argv[1]))
