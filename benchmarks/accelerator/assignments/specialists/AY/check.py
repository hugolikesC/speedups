"""Compare short walks and independently composed one-step transformations."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("queue_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ZERO = (0,) * 5
BASIS = tuple(tuple(int(i == j) for i in range(5)) for j in range(5))


def step_matrix(workload):
    # Sample a single step. Append a coordinate fixed at one for translation.
    origin = workload.direct(ZERO, 1)
    images = [workload.direct(unit, 1) for unit in BASIS]
    rows = tuple(tuple(image[i] - offset for image in images) + (offset,)
                 for i, offset in enumerate(origin))
    return rows + (ZERO + (1,),)


def dot(row, column):
    return sum(a * b for a, b in zip(row, column))


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, col) for col in columns) for row in left)


def power(matrix, count):
    result = tuple(tuple(int(i == j) for i in range(6)) for j in range(6))
    while count:
        if count & 1:
            result = compose(matrix, result)
        count >>= 1
        if count:
            matrix = compose(matrix, matrix)
    return result


def compare(state, ticks, expected):
    answer = advance(state, ticks)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == expected, (state, ticks, answer, expected)


def main(path):
    workload = load_workload(path)
    assert workload.NAMES == ("head", "tail", "width0", "width1", "width2")
    limit = 1_000_000
    states = [ZERO, *BASIS, (limit,) * 5, (-limit,) * 5,
              (limit, -limit, limit, -limit, 0), (30, -15, -2, -2, -2),
              (-40, 100, 10, -6, -10), (0, 0, 1, 2, 3)]
    states.extend(workload.generate(seed) for seed in range(8))
    rng = Random(214)
    states.extend(tuple(rng.randint(-limit, limit) for _ in ZERO) for _ in range(20))

    short = (*range(12), 29, 30, 31, 62, 63, 64)
    for state in states:
        for ticks in short:
            compare(state, ticks, workload.direct(state, ticks))

    # Split the horizon into two unequal runs. Power the sampled step for
    # each run, then extend their composition twice to cover all phases.
    stop = 10**15
    cut = stop // 7
    step = step_matrix(workload)
    combined = compose(power(step, stop - 2 - cut), power(step, cut))
    for ticks in range(stop - 2, stop + 1):
        for state in states:
            column = state + (1,)
            expected = tuple(dot(row, column) for row in combined[:-1])
            compare(state, ticks, expected)
        if ticks < stop:
            combined = compose(step, combined)
    print(f"Verified {len(states) * len(short)} literal and {3 * len(states)} composed cases")


if __name__ == "__main__":
    main(sys.argv[1])
