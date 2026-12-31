"""Independent checks using exact homogeneous matrices and short literal walks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    total = 0
    for a, b in zip(row, column, strict=True):
        term = a * b
        total += term
        assert term.bit_length() <= 4096 and total.bit_length() <= 4096
    return total


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(dot(row, col) for col in columns) for row in after)


def matrices(schedule):
    width = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = compose(step, period)
    # For Q equal to two periods, prove that the fourth forward
    # difference of Q**k vanishes from k = 3 onward.
    pair = compose(period, period)
    change = tuple(tuple(x - y for x, y in zip(row, unit))
                   for row, unit in zip(pair, identity))
    diff = compose(pair, compose(pair, pair))
    for _ in range(4):
        diff = compose(change, diff)
    assert all(x == 0 for row in diff for x in row)
    return steps, period


def powered(state, steps, period, ticks):
    q, tail = divmod(ticks, len(steps))
    vector = state + (1,)
    while q:
        if q & 1:
            vector = tuple(dot(row, vector) for row in period)
        q >>= 1
        if q:
            period = compose(period, period)
    for step in steps[:tail]:
        vector = tuple(dot(row, vector) for row in step)
    assert vector[-1] == 1
    return vector[:-1]


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 64
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(a*b for a, b in zip(row[:-1], state, strict=True))
                      for row in step)
    return state


def check_input(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(value) is int and abs(value) <= 1000000 for value in values)


def check():
    tests = cases()
    assert type(tests) is tuple and len(tests) == 8 and tests == cases()
    labels = tuple(test[0] for test in tests)
    low = -(1 << 63)
    near = small = partial = fits = beyond = 0
    for test in tests:
        assert type(test) is tuple and len(test) == 5
        label, state, schedule, ticks, expected = test
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 40 and labels.count(label) == 1
        d = len(state)
        assert 1 <= d <= 16 and type(ticks) is int and 0 <= ticks <= 10**15
        check_input(state, d)
        assert type(schedule) is tuple and 1 <= len(schedule) <= 16
        for step in schedule:
            assert type(step) is tuple and len(step) == d
            for row in step:
                check_input(row, d + 1)
        assert type(expected) is tuple and len(expected) == d
        assert all(type(value) is int and value.bit_length() <= 4096 for value in expected)
        steps, period = matrices(schedule)
        answer = powered(state, steps, period, ticks)
        assert answer == expected, (label, answer, expected)
        for count in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 31, 64):
            assert powered(state, steps, period, count) == literal(state, schedule, count), (label, count)
        near += ticks >= 999 * 10**12
        small += ticks <= 8
        partial += ticks % len(schedule) != 0
        signed = all(low <= value < -low for value in answer)
        fits += signed and min(answer) <= low + 3
        beyond += ticks >= 10**9 and not signed
    assert near >= 3 and small >= 2 and partial >= 1 and fits >= 2 and beyond >= 2
    print("Verified eight controls and 104 short walks")


if __name__ == "__main__":
    check()
