"""Independent exact checks using homogeneous matrices and literal steps."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stress


def dot(row, col):
    value = 0
    for a, b in zip(row, col):
        term = a * b
        assert term.bit_length() <= 4096
        value += term
        assert value.bit_length() <= 4096
    return value


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, column) for column in columns) for row in left)


def apply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def powered(state, schedule, ticks):
    size = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    phases = tuple(step + (identity[-1],) for step in schedule)
    periods, tail = divmod(ticks, len(phases))
    power = identity
    for phase in phases:
        power = multiply(phase, power)
    vector = state + (1,)
    while periods:
        if periods & 1:
            vector = apply(power, vector)
        periods //= 2
        if periods:
            power = multiply(power, power)
    for phase in phases[:tail]:
        vector = apply(phase, vector)
    assert vector[-1] == 1
    return vector[:-1]


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 200
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(row[-1] + sum(c * x for c, x in zip(row[:-1], state))
                      for row in step)
    return state


def shape(values, width):
    assert type(values) is tuple and len(values) == width
    assert all(type(v) is int and abs(v) <= 1000000 for v in values)


def verify(case):
    label, state, schedule, ticks, expected = case
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and len(label) <= 40
    d = len(state)
    assert 1 <= d <= 16
    shape(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            shape(row, d + 1)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(expected) is tuple and len(expected) == d
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)
    actual = powered(state, schedule, ticks)
    assert actual == expected, (label, actual, expected)
    for short in range(2 * len(schedule) + 4):
        assert powered(state, schedule, short) == literal(state, schedule, short), (label, short)
    if ticks <= 200:
        assert expected == literal(state, schedule, ticks)


def check_short_formulas():
    for ticks in (0, 1, 2, 5, 14, 16, 17, 31, 63, 79, 80, 81, 161):
        for case in (stress._stack(ticks), stress._balanced(ticks),
                     stress._rotation(ticks), stress._settlement(ticks // 3)):
            label, state, schedule, steps, expected = case
            assert expected == literal(state, schedule, steps), (label, steps)


def main():
    cases = stress.cases()
    assert type(cases) is tuple and len(cases) == 8
    assert cases == stress.cases()
    assert all(type(case) is tuple and len(case) == 5 for case in cases)
    labels = tuple(case[0] for case in cases)
    assert all(labels.count(label) == 1 for label in labels)
    for case in cases:
        verify(case)
    check_short_formulas()
    low, high = -(2**63), 2**63 - 1
    assert sum(t <= 8 for _, _, _, t, _ in cases) >= 2
    assert sum(10**15 - 20 <= t for _, _, _, t, _ in cases) >= 3
    assert any(t % len(s) for _, _, s, t, _ in cases)
    fits = tuple(result for _, _, _, _, result in cases
                 if all(low <= v <= high for v in result))
    assert any(low in row for row in fits) and any(high in row for row in fits)
    assert sum(t >= 10**12 and any(v < low or v > high for v in result)
               for _, _, _, t, result in cases) >= 2
    print("Eight exact controls passed matrix, short-walk and range checks.")


if __name__ == "__main__":
    main()
