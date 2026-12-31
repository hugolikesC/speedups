"""Compare the shortcut with literal turns and independent affine powers."""

import importlib.util
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def one_turn(workload):
    # Recover a homogeneous matrix using only one-turn observations.
    bias = workload.direct((0, 0, 0, 0), 1)
    images = [
        workload.direct(tuple(int(i == j) for i in range(4)), 1)
        for j in range(4)
    ]
    return tuple(
        tuple(image[i] - offset for image in images) + (offset,)
        for i, offset in enumerate(bias)
    ) + ((0, 0, 0, 0, 1),)


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(
        tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
        for row in after
    )


def power(step, ticks):
    result = tuple(tuple(int(i == j) for j in range(5)) for i in range(5))
    for bit in bin(ticks)[2:]:
        result = compose(result, result)
        if bit == "1":
            result = compose(step, result)
    return result


def verify(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == expected, (state, ticks, result, expected)


def main(path):
    spec = importlib.util.spec_from_file_location("workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == ("front_load", "back_load", "pieces", "seconds")

    limit = 1_000_000
    states = [
        (0, 0, 0, 0),
        (0, 1, -5, 9),
        (1, 0, 2, -8),
        (7, 7, 13, 6),
        (limit, -limit, -limit, limit),
        (-limit, limit, 1, 0),
        (limit, limit, limit, limit),
        (-limit, -limit, -limit, -limit),
    ]
    states.extend(workload.generate(seed) for seed in range(12))
    rng = Random(604)
    states.extend(tuple(rng.randint(-limit, limit) for _ in range(4)) for _ in range(20))

    for state in states:
        for ticks in (0, 1, 2, 3, 4, 5, 7, 8, 9, 20, 31, 32, 63, 64, 65):
            verify(state, ticks, workload.direct(state, ticks))

    step = one_turn(workload)
    last = 10**15
    for ticks in (2**49 + 1, last - 2, last - 1, last):
        transform = power(step, ticks)
        split = ticks // 3
        assert transform == compose(power(step, ticks - split), power(step, split))
        for state in states:
            vector = state + (1,)
            expected = tuple(
                sum(c * v for c, v in zip(row, vector)) for row in transform[:4]
            )
            verify(state, ticks, expected)


if __name__ == "__main__":
    main(sys.argv[1])
