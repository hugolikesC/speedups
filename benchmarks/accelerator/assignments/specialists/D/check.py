"""Check the shortcut against literal updates and independent matrix powers."""

import importlib.util
import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def apply(matrix, state):
    return tuple(sum(a * b for a, b in zip(row, state)) for row in matrix)


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(apply(columns, row) for row in left)


def power(matrix, count, identity):
    result = identity
    while count:
        if count & 1:
            result = compose(matrix, result)
        count //= 2
        if count:
            matrix = compose(matrix, matrix)
    return result


def verify(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == 8
    assert all(type(value) is int for value in actual)
    assert actual == expected, (state, ticks, actual, expected)


def main():
    spec = importlib.util.spec_from_file_location("workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == ("lanes", "incoming", "following", "sleeves", "hem",
                              "banding", "finished", "idle_slots")

    # The literal map is linear. Its images on unit vectors give its columns.
    zero = (0,) * 8
    units = tuple(tuple(int(i == j) for i in range(8)) for j in range(8))
    assert workload.direct(zero, 1) == zero
    step = tuple(zip(*(workload.direct(v, 1) for v in units)))
    rng = Random(5604)
    states = [zero, *units]
    states.extend(workload.generate(seed) for seed in range(32))
    states.extend(tuple(rng.randint(-10**6, 10**6) for _ in range(8)) for _ in range(48))
    states.extend(product((-10**6, 10**6), repeat=8))
    durations = (0, 1, 2, 3, 4, 5, 6, 17, 42)
    for state in states:
        for ticks in durations:
            verify(state, ticks, workload.direct(state, ticks))

    # Power only the one-tick reference. Also split the maximum run into
    # two odd lengths to check the placement of the alternating trays.
    horizon = 10**15
    odd = power(step, horizon - 1, units)
    even = compose(step, odd)
    first = horizon // 3
    assert compose(power(step, horizon - first, units), power(step, first, units)) == even
    for state in states:
        verify(state, horizon - 1, apply(odd, state))
        verify(state, horizon, apply(even, state))
    print(f"Verified {len(states) * len(durations)} short and {2 * len(states)} long advances.")


if __name__ == "__main__":
    main()
