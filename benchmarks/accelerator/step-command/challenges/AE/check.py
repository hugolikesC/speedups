"""Verify each control with homogeneous composition and small literal steps."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def values(row, length):
    assert type(row) is tuple and len(row) == length
    assert all(type(x) is int for x in row)


def schema(sample):
    assert type(sample) is tuple and len(sample) == 5
    label, state, schedule, ticks, expected = sample
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 40 and type(ticks) is int and 0 <= ticks <= 10**15
    d = len(state)
    assert 1 <= d <= 16
    values(state, d)
    assert max(map(abs, state)) <= 1000000
    values(expected, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            values(row, d + 1)
            assert max(map(abs, row)) <= 1000000


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 64
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
    return state


def apply(matrix, point):
    result = tuple(sum(a * b for a, b in zip(row, point)) for row in matrix)
    assert all(x.bit_length() <= 4096 for x in result)
    return result


def compose(after, before):
    return tuple(zip(*(apply(after, column) for column in zip(*before))))


def powered(state, schedule, ticks):
    d = len(state)
    bottom = ((0,) * d + (1,),)
    steps = tuple(step + bottom for step in schedule)
    period = steps[0]
    for step in steps[1:]:
        period = compose(step, period)
    q, r = divmod(ticks, len(steps))
    point = state + (1,)
    while q:
        if q & 1:
            point = apply(period, point)
        q //= 2
        if q:
            period = compose(period, period)
    for step in steps[:r]:
        point = apply(step, point)
    assert point[-1] == 1
    return point[:-1]


def check():
    samples = cases()
    assert type(samples) is tuple and len(samples) == 8
    assert len({sample[0] for sample in samples}) == 8
    low, high = -(1 << 63), (1 << 63) - 1
    near = small = wide = edges = 0
    for sample in samples:
        schema(sample)
        label, state, schedule, ticks, expected = sample
        p = len(schedule)
        assert ticks % p != 0
        actual = powered(state, schedule, ticks)
        assert actual == expected, (label, actual, expected)
        for length in (0, 1, p - 1, p, p + 1, 2 * p + ticks % p):
            assert powered(state, schedule, length) == literal(state, schedule, length), label
        if ticks <= 64:
            assert literal(state, schedule, ticks) == expected
            small += 1
        if ticks >= 10**15 - 3:
            near += 1
            wide += int(any(x < low or x > high for x in expected))
        if all(low <= x <= high for x in expected):
            edges += int(low in expected or high in expected)
        if label == "revision":
            assert powered(state, schedule, ticks - 1)[1] > high
            assert all(low <= x <= high for x in expected)
    assert near >= 3 and small >= 2 and wide >= 2 and edges >= 2
    print("Verified eight incomplete periods,", near, "near the horizon,",
          wide, "wide outputs and", edges, "exact signed boundaries.")


if __name__ == "__main__":
    check()
