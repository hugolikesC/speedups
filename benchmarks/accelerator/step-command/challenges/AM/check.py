"""Validate closed answers by powering homogeneous integer matrices."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    assert len(row) == len(column)
    products = tuple(a * b for a, b in zip(row, column))
    # The absolute sum bounds every product and every possible partial sum.
    assert sum(map(abs, products)).bit_length() <= 4096
    return sum(products)


def apply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def prefixes(schedule):
    d = len(schedule[0])
    current = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    last = current[-1]
    yield current
    for step in schedule:
        columns = tuple(zip(*current))
        current = tuple(apply(columns, row) for row in step + (last,))
        yield current


def powered(state, schedule, table, ticks):
    periods, phase = divmod(ticks, len(table) - 1)
    power = table[-1]
    vector = state + (1,)
    while periods:
        if periods & 1:
            vector = apply(power, vector)
        periods //= 2
        if periods:
            columns = tuple(zip(*power))
            power = tuple(apply(columns, row) for row in power)
    by_prefix = apply(table[phase], vector)
    for step in schedule[:phase]:
        vector = apply(step, vector) + (1,)
    assert vector == by_prefix and vector[-1] == 1
    return vector[:-1]


def input_row(row, size):
    assert type(row) is tuple and len(row) == size
    assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def check_one(label, state, schedule, ticks, expected):
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and len(label) <= 40
    assert 1 <= len(state) <= 16
    input_row(state, len(state))
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            input_row(row, len(state) + 1)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(x) is int and x.bit_length() <= 4096 for x in expected)

    table = tuple(prefixes(schedule))
    # Walk three complete periods and a partial step to exercise both
    # odd and even exponents and every possible residual phase.
    current = state
    for t in range(3 * len(schedule) + 2):
        assert powered(state, schedule, table, t) == current, (label, t)
        step = schedule[t % len(schedule)]
        current = tuple(
            row[-1] + sum(a * x for a, x in zip(row[:-1], current))
            for row in step
        )
    actual = powered(state, schedule, table, ticks)
    assert actual == expected, (label, actual, expected)


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 5 for item in data)
    assert len({item[0] for item in data}) == len(data)
    for case in data:
        check_one(*case)
    assert sum(t <= 5 for _, _, _, t, _ in data) >= 2
    assert sum(t >= 10**15 - 2 for _, _, _, t, _ in data) >= 3
    assert any(t % len(schedule) for _, _, schedule, t, _ in data)
    low, high = -(2**63), 2**63 - 1
    long_answers = tuple(answer for _, _, _, t, answer in data if t >= 10**12)
    assert sum(any(x < low or x > high for x in row) for row in long_answers) >= 2
    for end in (low, high):
        assert any(end in row and all(low <= x <= high for x in row)
                   for row in long_answers)
    print("All eight schedules passed, including both signed endpoints")
    print("Largest answer in bits", max(x.bit_length() for row in long_answers for x in row))


if __name__ == "__main__":
    check()
