"""Verify closed answers by homogeneous matrices and short literal runs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    total = 0
    for a, b in zip(row, column):
        term = a * b
        total += term
        assert term.bit_length() <= 4096 and total.bit_length() <= 4096
    return total


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, col) for col in columns) for row in left)


def powered(state, schedule, ticks):
    bottom = (0,) * len(state) + (1,)
    steps = tuple(step + (bottom,) for step in schedule)
    vector = tuple((x,) for x in state + (1,))
    whole, tail = divmod(ticks, len(steps))
    if whole:
        power = steps[0]
        for step in steps[1:]:
            power = multiply(step, power)
        while whole:
            if whole & 1:
                vector = multiply(power, vector)
            whole //= 2
            if whole:
                power = multiply(power, power)
    for step in steps[:tail]:
        vector = multiply(step, vector)
    assert vector[-1] == (1,)
    return tuple(row[0] for row in vector[:-1])


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 40
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(
            row[-1] + sum(row[j] * v for j, v in enumerate(state))
            for row in step
        )
    return state


def check_instance(entry):
    assert type(entry) is tuple and len(entry) == 5
    label, state, schedule, ticks, expected = entry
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
    result = powered(state, schedule, ticks)
    assert result == expected, (label, result, expected)
    for short in range(2 * len(schedule) + 3):
        assert powered(state, schedule, short) == literal(state, schedule, short), (label, short)


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8 and examples == cases()
    for entry in examples:
        check_instance(entry)
    labels = tuple(entry[0] for entry in examples)
    assert all(labels.count(label) == 1 for label in labels)
    assert sum(t <= 4 for _, _, _, t, _ in examples) >= 2
    assert sum(t >= 10**15 - 2 for _, _, _, t, _ in examples) >= 3
    assert any(t % len(s) for _, _, s, t, _ in examples)

    low, high = -(1 << 63), (1 << 63) - 1
    long_answers = tuple(answer for _, _, _, t, answer in examples if t >= 10**12)
    fitting = tuple(a for a in long_answers if all(low <= v <= high for v in a))
    assert len(long_answers) - len(fitting) >= 2
    assert any(high in a for a in fitting) and any(low in a for a in fitting)
    for label, _, _, _, answer in examples:
        if label == "latecorrection":
            a, b, c, net = answer
            assert a + b > high and a + b + c == net <= high
            assert all(low <= v <= high for v in answer)
        if label == "lanetotals":
            assert all(0 < v <= high for v in answer[:3])
            assert sum(answer[:3]) == answer[3] > high
        if label == "sixteenbins":
            assert answer[:4] == (low - 1, high, low, high + 1)


if __name__ == "__main__":
    check()
