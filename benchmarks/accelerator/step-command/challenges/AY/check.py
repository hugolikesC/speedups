"""Independently power homogeneous matrices and replay short prefixes."""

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


def product(left, right):
    columns = tuple(zip(*right, strict=True))
    return tuple(tuple(dot(row, col) for col in columns) for row in left)


def period(schedule, d):
    result = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    for step in schedule:
        result = product(step + ((0,) * d + (1,),), result)
    return result


def powered(state, schedule, ticks, base):
    count, extra = divmod(ticks, len(schedule))
    column = state + (1,)
    while count:
        if count & 1:
            column = tuple(dot(row, column) for row in base)
        count >>= 1
        if count:
            base = product(base, base)
    assert column[-1] == 1
    for step in schedule[:extra]:
        column = tuple(dot(row, column) for row in step) + (1,)
    return column[:-1]


def literal(state, schedule, ticks):
    assert ticks <= 32
    for t in range(ticks):
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in schedule[t % len(schedule)])
    return state


def signed64(value):
    return -(2**63) <= value < 2**63


def cancels(row, column):
    return (any(abs(x * y) >= 2**64 for x, y in zip(row, column, strict=True))
            and signed64(dot(row, column)))


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, state, schedule, ticks, expected = case
    assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
    assert 1 <= len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    d = len(state)
    assert type(state) is tuple and 1 <= d <= 16
    assert all(type(v) is int and abs(v) <= 1000000 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert type(expected) is tuple and len(expected) == d
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)

    base = period(schedule, d)
    for t in range(max(8, 2 * len(schedule) + 1)):
        assert powered(state, schedule, t, base) == literal(state, schedule, t), (label, t)
    assert powered(state, schedule, ticks, base) == expected, label
    if ticks <= 32:
        assert literal(state, schedule, ticks) == expected, label

    # Witness a product outside even unsigned 64 bits with a signed 64-bit
    # dot result, either in the last step or when squaring a full period.
    previous = powered(state, schedule, ticks - 1, base) + (1,)
    last = schedule[(ticks - 1) % len(schedule)]
    if not any(cancels(row, previous) for row in last):
        assert ticks >= 2 * len(schedule)
        assert any(cancels(row, col) for row in base for col in zip(*base)), label


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    for case in examples:
        validate(case)
    labels = tuple(case[0] for case in examples)
    assert all(labels.count(label) == 1 for label in labels)
    assert sum(t >= 10**15 - 100 for _, _, _, t, _ in examples) >= 3
    assert sum(t <= 10 for _, _, _, t, _ in examples) >= 2
    assert any(t % len(schedule) for _, _, schedule, t, _ in examples)
    assert sum(t > 10**14 and any(not signed64(x) for x in answer)
               for _, _, _, t, answer in examples) >= 2
    assert sum(all(signed64(x) for x in answer)
               and any(x in (-2**63, 2**63 - 1) for x in answer)
               for _, _, _, _, answer in examples) >= 2
    print("Verified eight exact controls, short prefixes, growth bounds and cancellation witnesses")


if __name__ == "__main__":
    main()
