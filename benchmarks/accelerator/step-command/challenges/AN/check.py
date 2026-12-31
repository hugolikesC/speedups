"""Check small prefixes by iteration and full runs by affine composition."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import _answer, cases


def literal(state, step):
    return tuple(
        row[-1] + sum(row[j] * value for j, value in enumerate(state))
        for row in step
    )


def dot(left, right):
    terms = tuple(x * y for x, y in zip(left, right))
    # Even an unfavourable addition order cannot exceed this magnitude.
    assert sum(map(abs, terms)).bit_length() <= 4096
    return sum(terms)


def compose(outer, inner):
    columns = tuple(zip(*inner))
    return tuple(tuple(dot(row, col) for col in columns) for row in outer)


def powered(state, schedule, ticks):
    width = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
    last = (identity[-1],)
    period = identity
    for step in schedule:
        period = compose(step + last, period)
    count, tail = divmod(ticks, len(schedule))
    result = identity
    while count:
        if count & 1:
            result = compose(period, result)
        count //= 2
        if count:
            period = compose(period, period)
    for step in schedule[:tail]:
        result = compose(step + last, result)
    return tuple(dot(row, state + (1,)) for row in result[:-1])


def check_row(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)


def check_case(label, state, schedule, ticks, expected):
    assert type(label) is str and 1 <= len(label) <= 40
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(ticks) is int and 0 <= ticks <= 10**15
    d = len(state)
    assert 1 <= d <= 16
    check_row(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            check_row(row, d + 1)
    assert type(expected) is tuple and len(expected) == d
    assert all(type(v) is int for v in expected)

    current = state
    for t in range(2 * len(schedule) + 6):
        assert current == _answer(label, state, t), (label, t)
        current = literal(current, schedule[t % len(schedule)])
    assert powered(state, schedule, ticks) == expected, label


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert len({case[0] for case in examples}) == 8
    for case in examples:
        assert type(case) is tuple and len(case) == 5
        check_case(*case)
    assert sum(t <= 8 for _, _, _, t, _ in examples) >= 2
    assert any(t % len(s) for _, _, s, t, _ in examples)
    minimum, maximum = -(2**63), 2**63 - 1
    for label, _, _, _, expected in examples:
        if label in ("ceiling", "floor"):
            assert all(minimum <= value <= maximum for value in expected)
            assert expected[-1] == (maximum if label == "ceiling" else minimum)
    long_runs = tuple(out for _, _, _, t, out in examples if t >= 10**15 - 5)
    assert len(long_runs) >= 3
    assert sum(any(v < minimum or v > maximum for v in out) for out in long_runs) >= 2


if __name__ == "__main__":
    main()
