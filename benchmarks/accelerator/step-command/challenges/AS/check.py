"""Verify the controls with homogeneous matrix powers and short direct runs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    assert len(row) == len(column)
    subtotal = 0
    for a, b in zip(row, column):
        product = a * b
        assert product.bit_length() <= 4096
        subtotal += product
        assert subtotal.bit_length() <= 4096
    return subtotal


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, column) for column in columns) for row in left)


def powered(state, schedule, ticks):
    size = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    steps = tuple(step + (identity[-1],) for step in schedule)
    current = state + (1,)
    turns, tail = divmod(ticks, len(steps))
    if turns:
        whole = identity
        for step in steps:
            whole = multiply(step, whole)
        while turns:
            if turns % 2:
                current = tuple(dot(row, current) for row in whole)
            turns //= 2
            if turns:
                whole = multiply(whole, whole)
    for step in steps[:tail]:
        current = tuple(dot(row, current) for row in step)
    assert current[-1] == 1
    return current[:-1]


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 64
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(a * x for a, x in zip(row[:-1], state))
                      for row in step)
    return state


def schema(record):
    assert type(record) is tuple and len(record) == 5
    label, state, schedule, ticks, expected = record
    assert type(label) is str and 1 <= len(label) <= 40
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1000000 for c in row)
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(x) is int and x.bit_length() <= 4096 for x in expected)


def transitions(record):
    label, state, schedule, ticks, expected = record
    if label == "expiredscale":
        assert literal(state, schedule, 3)[3] == -(10**24)
        assert literal(state, schedule, 4)[3] == 0
    elif label == "deposit":
        assert powered(state, schedule, ticks - 1)[2] == 2**63 - 1 - 9223
    elif label == "alternatingdebit":
        minimum = -(2**63)
        assert powered(state, schedule, ticks - 1) == (minimum + 13001, minimum + 7000)
    elif label == "cascade":
        assert literal(state, schedule, 14)[-1] == 0
        assert literal(state, schedule, 15)[-1] == -11
    elif label == "closingbatch":
        assert literal(state, schedule, 15) == (5, 17, 75)
        assert literal(state, schedule, 16) == (8, -58, 0)
        assert literal(state, schedule, 17) == (8, -58, 8)
    elif label == "counterbalance":
        assert powered(state, schedule, ticks - 1) == (10, 8, -1000000, 23, 0)
    elif label == "reopened":
        assert literal(state, schedule, 5) == (expected[3], 0, 0, 0)
        assert literal(state, schedule, 6) == (0, 0, 0, 0)
        assert literal(state, schedule, 7) == (999983, 0, 0, 0)


def check():
    controls = cases()
    assert type(controls) is tuple and len(controls) == 8 and cases() == controls
    labels = tuple(record[0] for record in controls)
    assert all(labels.count(label) == 1 for label in labels)
    low, high = -(2**63), 2**63 - 1
    tiny = near = partial = wide = limits = short = 0
    for record in controls:
        schema(record)
        label, state, schedule, ticks, expected = record
        period = len(schedule)
        tiny += ticks <= 4
        near += ticks >= 10**15 - 1
        partial += ticks % period != 0
        fits = all(low <= x <= high for x in expected)
        wide += ticks >= 10**15 - 1 and not fits
        limits += fits and (low in expected or high in expected)
        assert powered(state, schedule, ticks) == expected, label
        transitions(record)
        for t in range(2 * period + 5):
            assert powered(state, schedule, t) == literal(state, schedule, t), (label, t)
            short += 1
        if ticks <= 64:
            assert literal(state, schedule, ticks) == expected
    assert tiny >= 2 and near >= 3 and partial >= 1 and wide >= 2 and limits >= 2
    print(len(controls), "exact answers,", short, "short comparisons,",
          wide, "wide results and", limits, "signed endpoints verified")


if __name__ == "__main__":
    check()
