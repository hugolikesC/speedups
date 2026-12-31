"""Validate closed answers with exact homogeneous matrices and short walks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    total = 0
    for a, b in zip(row, column, strict=True):
        product = a * b
        assert product.bit_length() <= 4096
        total += product
        assert total.bit_length() <= 4096
    return total


def multiply(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(dot(row, col) for col in columns) for row in after)


def apply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def powered(state, schedule, ticks):
    d = len(state)
    last_row = (0,) * d + (1,)
    maps = tuple(step + (last_row,) for step in schedule)
    power = maps[0]
    for matrix in maps[1:]:
        power = multiply(matrix, power)
    periods, remainder = divmod(ticks, len(maps))
    x = state + (1,)
    while periods:
        if periods & 1:
            x = apply(power, x)
        periods //= 2
        if periods:
            power = multiply(power, power)
    for matrix in maps[:remainder]:
        x = apply(matrix, x)
    assert x[-1] == 1
    return x[:-1]


def row_value(row, state):
    return row[-1] + sum(row[j] * x for j, x in enumerate(state))


def literal(state, schedule, ticks):
    for k in range(ticks):
        step = schedule[k % len(schedule)]
        state = tuple(row_value(row, state) for row in step)
    return state


def overwritten(state, step):
    # Deliberately break simultaneous assignment to check test sensitivity.
    for i, row in enumerate(step):
        state = state[:i] + (row_value(row, state),) + state[i + 1:]
    return state


def valid_input(values):
    return type(values) is tuple and all(
        type(x) is int and abs(x) <= 1_000_000 for x in values
    )


def check(label, state, schedule, ticks, expected):
    assert type(label) is str and 1 <= len(label) <= 40
    assert label.isascii() and label.isalpha() and label.islower()
    assert valid_input(state) and 1 <= len(state) <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        assert all(valid_input(row) and len(row) == len(state) + 1 for row in step)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(x) is int for x in expected)

    first = literal(state, schedule, 1)
    assert overwritten(state, schedule[0]) != first, label
    if ticks == 1:
        assert first == expected, label
    p = len(schedule)
    for t in (0, 1, 2, p - 1, p, p + 1, 2 * p - 1, 2 * p, 2 * p + 1):
        assert powered(state, schedule, t) == literal(state, schedule, t), (label, t)
    actual = powered(state, schedule, ticks)
    assert actual == expected, (label, actual, expected)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert data == cases()
    assert all(type(case) is tuple and len(case) == 5 for case in data)
    labels = tuple(case[0] for case in data)
    assert all(labels.count(label) == 1 for label in labels)
    for case in data:
        check(*case)

    assert sum(t == 1 for _, _, _, t, _ in data) >= 3
    assert sum(t >= 10**15 - 3 for _, _, _, t, _ in data) >= 3
    assert any(t % len(s) for _, _, s, t, _ in data)
    long_answers = tuple(x for _, _, _, t, x in data if t >= 10**14)
    lo, hi = -(1 << 63), (1 << 63) - 1
    assert sum(min(x) < lo or max(x) > hi for x in long_answers) >= 2
    fits = tuple(x for x in long_answers if lo <= min(x) and max(x) <= hi)
    assert any(hi in x for x in fits) and any(lo in x for x in fits)
    print("Verified eight controls, including both signed endpoints and all one-step hazards.")


if __name__ == "__main__":
    main()
