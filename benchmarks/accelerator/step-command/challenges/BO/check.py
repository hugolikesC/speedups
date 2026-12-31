"""Check hand-derived answers by powering homogeneous integer matrices."""

from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def norm(matrix):
    return max(sum(map(abs, row)) for row in matrix)


def multiply(left, right):
    # This bounds the sum of the absolute products in every dot product,
    # even if large terms cancel in the final entry.
    assert (norm(left) * norm(right)).bit_length() <= 4096
    columns = tuple(zip(*right))
    return tuple(
        tuple(sum(a * b for a, b in zip(row, column) if a) for column in columns)
        for row in left
    )


def prefixes(schedule):
    width = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
    result = (identity,)
    for step in schedule:
        result += (multiply(step + (identity[-1],), result[-1]),)
    return result


def powered(state, transforms, ticks):
    whole, extra = divmod(ticks, len(transforms) - 1)
    column = tuple((value,) for value in state + (1,))
    power = transforms[-1]
    while whole:
        if whole & 1:
            column = multiply(power, column)
        whole >>= 1
        if whole:
            power = multiply(power, power)
    column = multiply(transforms[extra], column)
    assert column[-1] == (1,)
    return tuple(entry[0] for entry in column[:-1])


def literal(state, step):
    result = ()
    for row in step:
        value = row[-1]
        for i in range(len(state)):
            value += row[i] * state[i]
        result += (value,)
    return result


def check_input(case):
    assert type(case) is tuple and len(case) == 5
    label, state, schedule, ticks, expected = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(x) is int for x in expected)
    assert all(type(x) is int and abs(x) <= 10**6 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    for case in data:
        check_input(case)
    labels = tuple(case[0] for case in data)
    assert all(labels.count(name) == 1 for name in labels)
    edge = 2**63
    small = near_max_ticks = partial = wide = near_limit = 0
    for label, state, schedule, ticks, expected in data:
        transforms = prefixes(schedule)
        current = state
        # Exercise every residue twice, including tick zero and wraparound.
        for tick in range(2 * len(schedule) + 3):
            assert powered(state, transforms, tick) == current, (label, tick)
            current = literal(current, schedule[tick % len(schedule)])
        answer = powered(state, transforms, ticks)
        assert answer == expected, (label, answer, expected)
        if label == "reversal":
            previous = powered(state, transforms, ticks - 1)
            assert previous[0] >= edge and previous[1] < -edge
            assert literal(previous, schedule[1]) == expected
        fits = all(-edge <= x < edge for x in answer)
        small += ticks <= 5
        near_max_ticks += ticks >= 10**15 - 1
        partial += ticks % len(schedule) != 0
        wide += ticks >= 10**12 and not fits
        near_limit += ticks >= 10**12 and fits and all(abs(x) >= edge - 10 for x in answer)
    assert small >= 2 and near_max_ticks >= 3 and partial >= 1
    assert wide >= 2 and near_limit >= 2
    print("Eight controls passed, including short traces and signed boundary checks")


if __name__ == "__main__":
    check()
