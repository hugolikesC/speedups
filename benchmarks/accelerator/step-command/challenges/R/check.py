"""Verify hand-derived answers by composing homogeneous integer matrices."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def bits(matrix):
    return max(v.bit_length() for row in matrix for v in row)


def multiply(left, right):
    # A conservative bound includes every partial sum, even before cancellation.
    assert bits(left) + bits(right) + (len(right) - 1).bit_length() <= 4096
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def prefixes(schedule):
    size = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    prefix = (identity,)
    for step in schedule:
        prefix += (multiply(step + (identity[-1],), prefix[-1]),)
    return prefix


def powered(state, prefix, ticks):
    turns, tail = divmod(ticks, len(prefix) - 1)
    matrix, power = prefix[0], prefix[-1]
    while turns:
        if turns & 1:
            matrix = multiply(power, matrix)
        turns >>= 1
        if turns:
            power = multiply(power, power)
    transform = multiply(prefix[tail], matrix)
    column = tuple((value,) for value in state + (1,))
    result = multiply(transform, column)
    assert result[-1] == (1,)
    return tuple(row[0] for row in result[:-1])


def check_instance(label, state, schedule, ticks, expected):
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is type(expected) is type(schedule) is tuple
    assert 1 <= len(state) == len(expected) <= 16 and 1 <= len(schedule) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert all(type(x) is int for x in expected)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

    prefix = prefixes(schedule)
    actual = powered(state, prefix, ticks)
    assert actual == expected, (label, actual, expected)

    literal = state
    for t in range(2 * len(schedule) + 4):
        assert powered(state, prefix, t) == literal, (label, t)
        step = schedule[t % len(schedule)]
        literal = tuple(row[-1] + sum(row[j] * literal[j] for j in range(len(state)))
                        for row in step)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(case) is tuple and len(case) == 5 for case in data)
    assert len({case[0] for case in data}) == 8
    for case in data:
        check_instance(*case)
    assert sum(t <= 5 for _, _, _, t, _ in data) >= 2
    assert sum(t >= 10**15 - 10 for _, _, _, t, _ in data) >= 3
    assert any(t % len(schedule) for _, _, schedule, t, _ in data)
    assert sum(t >= 10**12 and any(x < -2**63 or x >= 2**63 for x in answer)
               for _, _, _, t, answer in data) >= 2
    assert sum(all(-2**63 <= x < 2**63 for x in answer)
               and any(abs(x) >= 2**63 - 16 for x in answer)
               for _, _, _, _, answer in data) >= 2
    print("Verified eight exact answers, short literal evolutions and size bounds.")


if __name__ == "__main__":
    main()
