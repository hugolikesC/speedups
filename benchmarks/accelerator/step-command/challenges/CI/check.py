"""Verify the controls with homogeneous matrices and short literal walks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


HORIZON = 10**15


def dot(row, col):
    total = 0
    for a, b in zip(row, col):
        product = a * b
        total += product
        assert product.bit_length() <= 4096 and total.bit_length() <= 4096
    return total


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(dot(row, col) for col in columns) for row in after)


def transforms(schedule):
    d = len(schedule[0])
    identity = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    whole = identity
    prefixes = (identity,)
    for step in schedule:
        whole = compose(step + (identity[-1],), whole)
        prefixes += (whole,)
    powers = (whole,)
    while len(powers) < (HORIZON // len(schedule)).bit_length():
        powers += (compose(powers[-1], powers[-1]),)
    return prefixes[:-1], powers


def powered(state, ticks, prefixes, powers):
    periods, rest = divmod(ticks, len(prefixes))
    vector = state + (1,)
    for i in range(periods.bit_length()):
        if periods & (1 << i):
            vector = tuple(dot(row, vector) for row in powers[i])
    vector = tuple(dot(row, vector) for row in prefixes[rest])
    assert vector[-1] == 1
    return vector[:-1]


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 40
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(x * k for x, k in zip(state, row[:-1]))
                      for row in step)
    return state


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels = set()
    short = long = beyond = partial = 0
    endpoints = set()
    for record in records:
        assert type(record) is tuple and len(record) == 5
        label, state, schedule, ticks, expected = record
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and 1 <= len(label) <= 40 and label not in labels
        labels.add(label)
        assert type(ticks) is int and 0 <= ticks <= HORIZON
        assert type(state) is tuple and 1 <= len(state) <= 16
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        assert state.count(1000000) >= 2
        assert type(schedule) is tuple and 1 <= len(schedule) <= 16
        for step in schedule:
            assert type(step) is tuple and len(step) == len(state)
            for row in step:
                assert type(row) is tuple and len(row) == len(state) + 1
                assert all(type(v) is int and abs(v) <= 1000000 for v in row)
        assert type(expected) is tuple and len(expected) == len(state)
        assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)

        prefixes, powers = transforms(schedule)
        assert powered(state, ticks, prefixes, powers) == expected, label
        for k in range(2 * len(schedule) + 6):
            assert powered(state, k, prefixes, powers) == literal(state, schedule, k), (label, k)
        # The small controls must also remain bounded at the full horizon.
        powered(state, HORIZON, prefixes, powers)
        if ticks <= 8:
            assert expected == literal(state, schedule, ticks)
            short += 1
        long += ticks >= HORIZON - 1
        partial += ticks % len(schedule) != 0
        if any(v < -(1 << 63) or v >= (1 << 63) for v in expected):
            beyond += ticks >= HORIZON - 1
        else:
            endpoints.update(set(expected) & {-(1 << 63), (1 << 63) - 1})
    assert short >= 2 and long >= 3 and beyond >= 2 and partial >= 1
    assert endpoints == {-(1 << 63), (1 << 63) - 1}


if __name__ == "__main__":
    check()
