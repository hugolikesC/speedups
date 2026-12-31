"""Validate short runs directly and large totals via affine composition."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def apply(matrix, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in matrix)


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(apply(columns, row) for row in left)


def by_matrix(state, schedule, ticks):
    # Homogeneous coordinates retain the constant term for every daily map.
    power = tuple(tuple(int(i == j) for j in range(8)) for i in range(8))
    anchor = power[-1]
    for day in schedule:
        power = compose(day + (anchor,), power)
    quotient, remainder = divmod(ticks, 7)
    vector = state + (1,)
    while quotient:
        if quotient & 1:
            vector = apply(power, vector)
        quotient //= 2
        if quotient:
            power = compose(power, power)
    for day in schedule[:remainder]:
        vector = apply(day, vector) + (1,)
    return vector[:-1]


def verify(data, expected):
    state, schedule, ticks = data
    value = solve(state, schedule, ticks)
    assert type(value) is tuple and len(value) == 7
    assert all(type(q) is int for q in value)
    assert value == expected, (ticks, value, expected)
    assert sum(value[:3]) == sum(state[:3])
    assert sum(value[3:6]) == sum(state[3:6])
    return value


def run(path):
    spec = importlib.util.spec_from_file_location("roster", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    count = 0
    for seed in (-3401, -3, -1, 0, 1, 2, 17, 63, 428, 10**24):
        for ticks in (*range(23), 27, 28, 29, 40, 41, 42, 43, 97):
            data = workload.generate(seed, ticks)
            verify(data, workload.direct(*data))
            count += 1

    # Start just before a Sunday, then check transitions past the next weekend.
    for seed, start in ((-17, 7*10**13 - 1), (81, 10**15 - 12)):
        data = workload.generate(seed, start)
        state, schedule, _ = data
        result = verify(data, by_matrix(*data))
        for t in range(start, start + 12):
            expected = apply(schedule[t % 7], result + (1,))
            result = verify((state, schedule, t + 1), expected)
        assert result == by_matrix(state, schedule, start + 12)
    print(count, "direct comparisons and two long sequences passed")


if __name__ == "__main__":
    run(sys.argv[1])
