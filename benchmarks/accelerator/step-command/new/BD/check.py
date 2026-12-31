"""Check each booking window using the full simultaneous affine rule."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def validate(seed, ticks):
    data = generate(seed, ticks)
    assert type(data) is tuple and data == generate(seed, ticks)
    state, schedule, count = data
    assert type(count) is int and count == ticks
    assert generate(seed, 0) == (state, schedule, 0)
    assert type(state) is tuple and len(state) == 5
    assert all(type(v) is int and abs(v) <= 10**6 for v in state)
    assert type(schedule) is tuple and 4 <= len(schedule) <= 7
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 10**6 for v in row)
    return data


def generic(state, schedule, ticks):
    for index in range(ticks):
        step = schedule[index % len(schedule)]
        old = state
        state = tuple(row[-1] + sum(c * v for c, v in zip(row, old)) for row in step)
        assert 0 <= state[0] <= 20 and 0 <= state[1] <= 20 - state[0]
        assert state[1] <= old[0]
        assert state[2] >= old[2] and state[3] >= old[3] and state[4] > old[4]
    return state


def product(left, right):
    columns = tuple(zip(*right))
    result = tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                   for row in left)
    assert all(v.bit_length() <= 4096 for row in result for v in row)
    return result


def large_check(seed):
    state, schedule, ticks = validate(seed, 10**15)
    steps = tuple(step + ((0, 0, 0, 0, 0, 1),) for step in schedule)
    period = steps[0]
    for step in steps[1:]:
        period = product(step, period)
    cycles, tail = divmod(ticks, len(schedule))
    vector = tuple((v,) for v in state + (1,))
    while cycles:
        if cycles & 1:
            vector = product(period, vector)
        cycles >>= 1
        if cycles:
            period = product(period, period)
    for step in steps[:tail]:
        vector = product(step, vector)
    first = generic(state, schedule, len(schedule) + tail)
    second = generic(first, schedule[tail:] + schedule[:tail], len(schedule))
    remaining = ticks // len(schedule) - 1
    assert tuple(row[0] for row in vector) == tuple(
        a + remaining * (b - a) for a, b in zip(first, second)
    ) + (1,)


def check():
    # With nine occupied and one held, the first 15 minutes supply 150
    # free and 135 occupied door-minutes. The fifth slot has two held.
    hand = (
        (9, 1, 0, 0, 0),
        (12, 1, 150, 135, 1),
        (14, 1, 290, 375, 2),
        (10, 6, 340, 515, 8),
        (9, 2, 400, 665, 10),
        (12, 1, 535, 800, 11),
    )
    for ticks, expected in enumerate(hand):
        data = validate(0, ticks)
        assert direct(*data) == generic(*data) == expected

    rng = Random(873401)
    for _ in range(260):
        data = validate(rng.randint(-10**9, 10**9), rng.randrange(61))
        result = direct(*data)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == generic(*data), data
    for seed in (0, -1, 1, -2, 2**92 + 3141, -28735):
        large_check(seed)
    print("Six hand calculations, 260 small comparisons and six long checks")


if __name__ == "__main__":
    check()
