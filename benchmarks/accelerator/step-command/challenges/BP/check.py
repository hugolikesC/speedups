"""Independent homogeneous matrix powers and short, simultaneous replays."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inner(left, right):
    total = 0
    for a, b in zip(left, right, strict=True):
        term = a * b
        assert term.bit_length() <= 4096
        total += term
        assert total.bit_length() <= 4096
    return total


def compose(after, before):
    columns = tuple(zip(*before, strict=True))
    return tuple(tuple(inner(row, col) for col in columns) for row in after)


def powered(state, schedule, ticks):
    last = (0,) * len(state) + (1,)
    steps = tuple(step + (last,) for step in schedule)
    vector = state + (1,)
    count, tail = divmod(ticks, len(steps))
    if count:
        matrix = steps[0]
        for step in steps[1:]:
            matrix = compose(step, matrix)
        while count:
            if count & 1:
                vector = tuple(inner(row, vector) for row in matrix)
            count >>= 1
            if count:
                matrix = compose(matrix, matrix)
    for step in steps[:tail]:
        vector = tuple(inner(row, vector) for row in step)
    assert vector[-1] == 1
    return vector[:-1]


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 33
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(
            row[-1] + sum(c * x for c, x in zip(row[:-1], state, strict=True))
            for row in step
        )
    return state


def inputs(vector, width):
    assert type(vector) is tuple and len(vector) == width
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in vector)


def check_case(label, state, schedule, ticks, expected):
    assert type(label) is str and 1 <= len(label) <= 40
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(ticks) is int and 0 <= ticks <= 10**15
    width = len(state)
    assert 1 <= width <= 16
    inputs(state, width)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == width
        for row in step:
            inputs(row, width + 1)
    assert type(expected) is tuple and len(expected) == width
    assert all(type(x) is int for x in expected)
    assert powered(state, schedule, ticks) == expected, label
    for short in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 31, 32, 33):
        observed = literal(state, schedule, short)
        assert powered(state, schedule, short) == observed, (label, short)
        if ticks == short:
            assert observed == expected, label


def fits(answer):
    return all(-(2**63) <= x < 2**63 for x in answer)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert all(type(example) is tuple and len(example) == 5 for example in examples)
    labels = tuple(example[0] for example in examples)
    assert all(labels.count(label) == 1 for label in labels)
    for example in examples:
        check_case(*example)
    assert sum(t == 10**15 for _, _, _, t, _ in examples) >= 3
    assert sum(t <= 4 for _, _, _, t, _ in examples) >= 2
    assert any(t % len(steps) for _, _, steps, t, _ in examples)
    assert sum(t >= 10**9 and not fits(y) for _, _, _, t, y in examples) >= 2
    near = tuple(y for _, _, _, _, y in examples if fits(y) and max(y) >= 2**63 - 2)
    assert len(near) >= 4
    assert any(2**63 - 1 in y for y in near)
    assert any(2**63 - 2 in y for y in near)
    assert any(2**63 in y for _, _, _, _, y in examples)
    print(f"8 exact controls and 128 short replays passed. {len(near)} fit near the positive limit.")


if __name__ == "__main__":
    main()
