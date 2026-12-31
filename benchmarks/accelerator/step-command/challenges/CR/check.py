"""Verify the formula controls by bounded homogeneous matrix powers."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(record):
    assert type(record) is tuple and len(record) == 5
    label, state, schedule, ticks, expected = record
    assert type(label) is str and 1 <= len(label) <= 40
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)


def dot(row, column):
    total = 0
    for a, b in zip(row, column):
        product = a*b
        assert product.bit_length() <= 4096
        total += product
        assert total.bit_length() <= 4096
    return total


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, col) for col in columns) for row in left)


def transform(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def period_and_steps(schedule):
    n = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = product(step, period)

    # A zero nth difference on both parities proves polynomial growth of
    # every entry after the first period, including the affine offsets.
    delta = tuple(tuple(x-y for x, y in zip(row, unit))
                  for row, unit in zip(product(period, period), identity))
    difference = period
    for _ in range(n):
        difference = product(difference, delta)
    assert all(v == 0 for row in difference for v in row)
    return period, steps


def powered(state, period, steps, ticks):
    full, tail = divmod(ticks, len(steps))
    vector = state + (1,)
    while full:
        if full & 1:
            vector = transform(period, vector)
        full >>= 1
        if full:
            period = product(period, period)
    for step in steps[:tail]:
        vector = transform(step, vector)
    assert vector[-1] == 1
    return vector[:-1]


def verify(label, state, schedule, ticks, expected):
    period, steps = period_and_steps(schedule)
    assert powered(state, period, steps, ticks) == expected, label
    current = state
    for t in range(3*len(schedule) + 2):
        assert powered(state, period, steps, t) == current, (label, t)
        if t == ticks:
            assert current == expected, label
        step = schedule[t % len(schedule)]
        current = tuple(row[-1] + sum(row[j]*v for j, v in enumerate(current))
                        for row in step)


if __name__ == "__main__":
    records = cases()
    assert type(records) is tuple and len(records) == 8
    for item in records:
        validate(item)
        verify(*item)
    labels = tuple(item[0] for item in records)
    assert all(labels.count(name) == 1 for name in labels)
    assert sum(ticks == 10**15 for _, _, _, ticks, _ in records) >= 3
    assert sum(ticks <= 5 for _, _, _, ticks, _ in records) >= 2
    assert any(ticks % len(schedule) for _, _, schedule, ticks, _ in records)
    long_results = tuple(answer for _, _, _, ticks, answer in records if ticks >= 10**9)
    assert sum(any(x < -(2**63) or x >= 2**63 for x in answer) for answer in long_results) >= 2
    for limit in (-(2**63), 2**63 - 1):
        assert any(limit in answer and all(-(2**63) <= x < 2**63 for x in answer)
                   for answer in long_results)
    print("Verified eight controls, both signed limits and polynomial growth.")
