"""Verify the analytic controls by homogeneous integer matrix products."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def dot(a, b):
    value = sum(x * y for x, y in zip(a, b))
    assert value.bit_length() <= 4096
    return value


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, col) for col in columns) for row in left)


def apply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def powered(state, schedule, ticks):
    last = (0,) * len(state) + (1,)
    matrices = tuple(step + (last,) for step in schedule)
    whole, extra = divmod(ticks, len(schedule))
    power = matrices[0]
    for matrix in matrices[1:]:
        power = multiply(matrix, power)
    vector = state + (1,)
    while whole:
        if whole & 1:
            vector = apply(power, vector)
        whole >>= 1
        if whole:
            power = multiply(power, power)
    for matrix in matrices[:extra]:
        vector = apply(matrix, vector)
    assert vector[-1] == 1
    return vector[:-1]


def literal_step(state, step):
    # No homogeneous coordinate or composition in this calculation.
    return tuple(row[-1] + sum(row[j] * v for j, v in enumerate(state))
                 for row in step)


def validate(label, state, schedule, ticks, expected):
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(v) is int and abs(v) <= 10**6 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 10**6 for v in row)
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(v) is int for v in expected)
    actual = powered(state, schedule, ticks)
    assert actual == expected, (label, actual, expected)
    current = state
    for length in range(28):
        assert powered(state, schedule, length) == current, (label, length)
        current = literal_step(current, schedule[length % len(schedule)])


def check():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    assert len({entry[0] for entry in entries}) == len(entries)
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 5
        validate(*entry)
    assert sum(ticks <= 5 for _, _, _, ticks, _ in entries) >= 2
    assert sum(ticks >= 10**15 - 10 for _, _, _, ticks, _ in entries) >= 3
    assert any(ticks % len(schedule) for _, _, schedule, ticks, _ in entries)
    lo, hi = -(2**63), 2**63 - 1
    large = tuple(answer for _, _, _, ticks, answer in entries if ticks >= 10**12)
    assert sum(any(v < lo or v > hi for v in answer) for answer in large) >= 2
    fitting = tuple(answer for answer in large if all(lo <= v <= hi for v in answer))
    assert any(lo in answer for answer in fitting)
    assert any(hi in answer for answer in fitting)
    print("Eight analytic results and 224 short prefixes verified")


if __name__ == "__main__":
    check()
