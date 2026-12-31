"""Independent affine composition and short direct checks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    products = tuple(a * b for a, b in zip(row, column) if a and b)
    # The absolute sum bounds every term and every partial sum.
    assert sum(map(abs, products)).bit_length() <= 4096
    return sum(products)


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(dot(row, col) for col in columns) for row in after)


def apply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def homogeneous(schedule, d):
    final_row = (0,) * d + (1,)
    steps = tuple(step + (final_row,) for step in schedule)
    period = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    for step in steps:
        period = compose(step, period)
    return steps, period


def powered(state, steps, period, ticks):
    whole, remainder = divmod(ticks, len(steps))
    vector = state + (1,)
    power = period
    while whole:
        if whole & 1:
            vector = apply(power, vector)
        whole >>= 1
        if whole:
            power = compose(power, power)
    for step in steps[:remainder]:
        vector = apply(step, vector)
    assert vector[-1] == 1
    return vector[:-1]


def literal_step(state, step):
    return tuple(
        row[-1] + sum(coefficient * value for coefficient, value in zip(row[:-1], state))
        for row in step
    )


def integer_tuple(values, length, limit):
    assert type(values) is tuple and len(values) == length
    assert all(type(v) is int and abs(v) <= limit for v in values)


def check(label, state, schedule, ticks, expected):
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    d = len(state)
    assert 1 <= d <= 16
    integer_tuple(state, d, 10**6)
    integer_tuple(expected, d, (1 << 4096) - 1)
    assert type(schedule) is tuple and len(schedule) == 16
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            integer_tuple(row, d + 1, 10**6)

    steps, period = homogeneous(schedule, d)
    actual = powered(state, steps, period, ticks)
    assert actual == expected, (label, ticks, actual, expected)
    current = state
    # Every prefix before a complete period and again after one and two.
    for t in range(3 * len(schedule)):
        assert powered(state, steps, period, t) == current, (label, t)
        current = literal_step(current, schedule[t % len(schedule)])


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    assert all(type(item) is tuple and len(item) == 5 for item in entries)
    assert len(frozenset(item[0] for item in entries)) == 8
    for item in entries:
        check(*item)
    low, high = -(1 << 63), (1 << 63) - 1
    assert sum(t <= 17 for _, _, _, t, _ in entries) >= 2
    assert sum(t >= 10**15 - 16 for _, _, _, t, _ in entries) >= 3
    assert sum(t > 10**12 and any(v < low or v > high for v in expected)
               for _, _, _, t, expected in entries) >= 2
    for endpoint in (low, high):
        assert any(endpoint in expected and all(low <= v <= high for v in expected)
                   for _, _, _, _, expected in entries)
    assert len(frozenset(t % 16 for _, _, _, t, _ in entries)) >= 6
    print("Eight exact controls verified with 384 additional short comparisons")


if __name__ == "__main__":
    main()
