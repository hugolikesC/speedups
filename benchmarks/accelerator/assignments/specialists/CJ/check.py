"""Compare the ferry shortcut with short walks and composed linear maps."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(filename):
    spec = spec_from_file_location("ferry_workload", filename)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload.py path")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.NAMES == ("next_m", "opposite_m", "shift_m", "weekly_left_m")
    return module


def apply_columns(columns, state):
    return tuple(sum(a * b for a, b in zip(row, state)) for row in zip(*columns))


def composed_columns(workload, ticks):
    # The step is linear. Starting from the identity, append each binary
    # digit by composing the current map with itself, then taking one
    # literal step on every column if the digit is one.
    columns = tuple(tuple(int(i == j) for i in range(4)) for j in range(4))
    for digit in bin(ticks)[2:]:
        columns = tuple(apply_columns(columns, col) for col in columns)
        if digit == "1":
            columns = tuple(workload.direct(col, 1) for col in columns)
    return columns


def check_answer(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 4
    assert all(type(value) is int for value in result)
    assert result == expected, (state, ticks, result, expected)
    assert result[2] + result[3] == state[2] + state[3]


def main(filename):
    workload = load_workload(filename)
    cap = 1000000
    states = [
        (0, 0, 0, 0),
        (0, 23, -17, 7),
        (19, 0, 0, 19),
        (27, 27, 27, -27),
        (13, 21, 8, 1),
        (cap, -cap, -cap, cap),
        (-cap, cap, cap, -cap),
        (cap, cap, cap, -cap),
        (-cap, -cap, -cap, cap),
        (cap, 1 - cap, 0, -1),
    ]
    states.extend(tuple(int(i == j) for i in range(4)) for j in range(4))
    states.extend(workload.generate(seed) for seed in range(12))
    rng = Random(5604)
    states.extend(tuple(rng.randint(-cap, cap) for _ in range(4)) for _ in range(18))

    durations = (0, 1, 2, 3, 4, 5, 6, 7, 14, 15, 16, 17, 31, 32, 33, 100, 101)
    for ticks in durations:
        columns = composed_columns(workload, ticks)
        for state in states:
            walked = workload.direct(state, ticks)
            assert apply_columns(columns, state) == walked
            check_answer(state, ticks, walked)

    horizon = 10**15
    for ticks in (horizon - 1, horizon):
        columns = composed_columns(workload, ticks)
        for state in states:
            result = apply_columns(columns, state)
            check_answer(state, ticks, result)
            for tail in (1, 2, 37):
                split = advance(state, ticks - tail)
                assert workload.direct(split, tail) == result
    print(len(states) * len(durations), "short comparisons and",
          2 * len(states), "long comparisons passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    main(sys.argv[1])
