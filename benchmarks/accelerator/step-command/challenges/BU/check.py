"""Verify the controls by exact homogeneous powers and short literal walks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import _instances, cases


def dot(row, column):
    total = 0
    for a, b in zip(row, column):
        term = a * b
        total += term
        assert term.bit_length() <= 4096 and total.bit_length() <= 4096
    return total


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, column) for column in columns) for row in left)


def powered(state, schedule, ticks):
    d = len(state)
    steps = tuple(step + ((0,) * d + (1,),) for step in schedule)
    whole, residual = divmod(ticks, len(steps))
    power = steps[0]
    for step in steps[1:]:
        power = compose(step, power)
    column = tuple((v,) for v in state + (1,))
    while whole:
        if whole & 1:
            column = compose(power, column)
        whole //= 2
        if whole:
            power = compose(power, power)
    for step in steps[:residual]:
        column = compose(step, column)
    assert column[-1] == (1,)
    return tuple(row[0] for row in column[:-1])


def literal_step(state, step):
    return tuple(row[-1] + sum(row[j] * x for j, x in enumerate(state))
                 for row in step)


def verify_partitions(item, groups):
    label, state, schedule, ticks, expected = item
    if not groups:
        return
    assert tuple(sorted(i for g in groups for i in g)) == tuple(range(len(state)))
    for group in groups:
        for step in schedule:
            assert all(step[i][j] == 0 for i in group for j in range(len(state))
                       if j not in group)
        substate = tuple(state[i] for i in group)
        rows = tuple(tuple(tuple(step[i][j] for j in group) + (step[i][-1],)
                           for i in group) for step in schedule)
        assert powered(substate, rows, ticks) == tuple(expected[i] for i in group), label


def validate(item):
    assert type(item) is tuple and len(item) == 5
    label, state, schedule, ticks, expected = item
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(v) is int and abs(v) <= 1000000 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)
    assert powered(state, schedule, ticks) == expected, label


def check():
    tests = cases()
    assert type(tests) is tuple and len(tests) == 8 and tests == cases()
    labels = tuple(item[0] for item in tests)
    assert all(labels.count(name) == 1 for name in labels)
    partitions = (
        ((0, 2), (1, 3)),
        ((0, 1), (2, 3)),
        ((0, 1), (2, 3)),
        (),
        (tuple(range(9)), tuple(range(9, 16))),
        ((0, 1), (2,)),
        (),
        ((0, 1), (2, 3, 4), (5, 6, 7, 8, 9)),
    )
    for item, groups in zip(tests, partitions):
        validate(item)
        verify_partitions(item, groups)

    assert sum(t[3] <= 5 for t in tests) >= 2
    assert sum(t[3] >= 10**15 - 3 for t in tests) >= 3
    assert any(t[3] % len(t[2]) for t in tests)
    limit = 1 << 63
    assert sum(t[3] > 10**12 and any(v < -limit or v >= limit for v in t[4])
               for t in tests) >= 2
    assert tests[2][4] == (limit - 1, 23, -limit, -11)
    assert tests[3][4][0] == limit - 23
    assert tests[6][4][0] == limit - 8
    for i in (2, 3, 6):
        assert all(-limit <= v < limit for v in tests[i][4])

    current = tuple(t[1] for t in tests)
    for tick in range(34):
        short = _instances((tick,) * 8)
        for original, item, value in zip(tests, short, current):
            assert item[:3] == original[:3] and item[3] == tick
            assert item[4] == value, (item[0], tick, value, item[4])
        current = tuple(literal_step(x, t[2][tick % len(t[2])])
                        for x, t in zip(current, tests))
    print("Eight full controls, thirteen separate blocks and 272 short states verified")


if __name__ == "__main__":
    check()
