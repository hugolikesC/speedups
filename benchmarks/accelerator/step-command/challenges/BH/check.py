"""Verify closed totals by homogeneous matrices and small simultaneous updates."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def dot(a, b):
    value = sum(x * y for x, y in zip(a, b))
    assert value.bit_length() <= 4096
    return value


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(dot(row, col) for col in columns) for row in after)


def apply(matrix, point):
    return tuple(dot(row, point) for row in matrix)


def complete_period(schedule):
    d = len(schedule[0])
    last = ((0,) * d + (1,),)
    period = schedule[0] + last
    for step in schedule[1:]:
        period = compose(step + last, period)
    return period


def advance(state, schedule, period, ticks):
    point = state + (1,)
    cycles, remainder = divmod(ticks, len(schedule))
    power = period
    while cycles:
        if cycles & 1:
            point = apply(power, point)
        cycles //= 2
        if cycles:
            power = compose(power, power)
    for step in schedule[:remainder]:
        point = apply(step, point) + (1,)
    assert point[-1] == 1
    return point[:-1]


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 35
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
    return state


def schema(case):
    assert type(case) is tuple and len(case) == 5
    label, state, schedule, ticks, expected = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    for case in batch:
        schema(case)
    assert len({case[0] for case in batch}) == 8
    assert sum(case[3] >= 10**15 - 5 for case in batch) >= 3
    assert sum(case[3] <= 5 for case in batch) >= 2
    assert any(ticks % len(schedule) for _, _, schedule, ticks, _ in batch)
    limits = (-(2**63), 2**63 - 1)
    assert all(any(edge in case[4] for case in batch) for edge in limits)
    assert sum(ticks > 10**14 and any(x < limits[0] or x > limits[1] for x in expected)
               for _, _, _, ticks, expected in batch) >= 2
    for label, state, schedule, ticks, expected in batch:
        period = complete_period(schedule)
        assert advance(state, schedule, period, ticks) == expected, label
        if ticks <= 35:
            assert literal(state, schedule, ticks) == expected, label
        for t in range(2 * len(schedule) + 3):
            assert advance(state, schedule, period, t) == literal(state, schedule, t), (label, t)
        # Include a short full rotation even for schedules of length one.
        for t in (14, 15, 16, 31):
            assert advance(state, schedule, period, t) == literal(state, schedule, t), (label, t)


if __name__ == "__main__":
    check()
