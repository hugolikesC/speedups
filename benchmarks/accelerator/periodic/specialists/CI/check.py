"""Check short horizons by simulation and long horizons by matrix powers."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def literal(state, schedule, ticks):
    assert ticks <= 64
    for t in range(ticks):
        updated = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for j, field in enumerate(state):
                value += row[j] * field
            updated.append(value)
        state = tuple(updated)
    return state


def matrix_product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def by_matrix(state, schedule, ticks):
    size = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    steps = tuple(step + (identity[-1],) for step in schedule)
    power = identity
    for step in steps:
        power = matrix_product(step, power)
    result = identity
    count, tail = divmod(ticks, len(steps))
    while count:
        if count & 1:
            result = matrix_product(power, result)
        count >>= 1
        if count:
            power = matrix_product(power, power)
    for step in steps[:tail]:
        result = matrix_product(step, result)
    vector = state + (1,)
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in result[:-1])


def verify(state, schedule, ticks, expected):
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def small(workload):
    rng = Random(61293)
    for variant in range(64):
        seed = 64 * rng.randint(-1000, 1000) + variant
        changed = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(6))
        for tail in range(5):
            ticks = 5 * (variant % 13) + tail
            original, schedule, n = workload.generate(seed, ticks)
            assert n == ticks
            for state in (original, changed):
                answer = literal(state, schedule, ticks)
                assert answer == workload.direct(state, schedule, ticks)
                verify(state, schedule, ticks, answer)

    # Changing only the initial batch changes every positive closing
    # balance by that amount, including when the first week is incomplete.
    low = (1_000_000, -1_000_000, -2, 6, -893, 241)
    high = (1_000_000, 1_000_000, -2, 6, -893, 241)
    for ticks in (0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 64):
        _, schedule, _ = workload.generate(-1, ticks)
        for state in (low, high, (0,) * 6):
            answer = literal(state, schedule, ticks)
            assert answer == workload.direct(state, schedule, ticks)
            verify(state, schedule, ticks, answer)
        if ticks:
            a = advance(low, schedule, ticks)
            b = advance(high, schedule, ticks)
            assert tuple(y - x for x, y in zip(a, b)) == (0, 0, 2_000_000, 0, 0, 2_000_000 * ticks)


def large(workload):
    changed = (-1_000_000, -37, 74, -1_000_000, 1_000_000, -18)
    for offset, seed in enumerate((63, 0, -8196, 72, 1_000_009)):
        initial, schedule, n = workload.generate(seed, 10**15 - offset)
        for state in (initial, changed):
            verify(state, schedule, n, by_matrix(state, schedule, n))


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("workshop", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    small(workload)
    large(workload)
    print("Passed 673 literal comparisons and ten independent long-horizon matrix checks.")
