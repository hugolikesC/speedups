"""Validate the log schema, update order and growth of the period map."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        previous = state + (1,)
        state = tuple(sum(a*b for a, b in zip(row, previous)) for row in schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check_vector(vector, length):
    assert type(vector) is tuple and len(vector) == length
    assert all(type(v) is int and abs(v) <= 1000000 for v in vector)


def check_case(seed, ticks):
    data = generate(seed, ticks)
    assert type(data) is tuple and data == generate(seed, ticks)
    state, schedule, count = data
    assert type(count) is int and count == ticks
    assert (state, schedule) == generate(seed, 10**15)[:2]
    check_vector(state, 7)
    assert type(schedule) is tuple and len(schedule) == 5
    for step in schedule:
        assert type(step) is tuple and len(step) == 7
        for row in step:
            check_vector(row, 8)
    answer = direct(*data)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == generic(*data), (seed, ticks)
    assert data == generate(seed, ticks)


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a*b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def check_powers(schedule):
    identity = tuple(tuple(int(i == j) for j in range(8)) for i in range(8))
    power = identity
    for step in schedule:
        power = compose(step + (identity[-1],), power)
    twice = compose(power, power)
    thrice = compose(power, twice)
    for a, b, c in zip(power, twice, thrice):
        for x, y, z in zip(a, b, c):
            # Left multiplication by the period preserves this difference.
            assert z - y == y - x
            assert abs(x) + 10**15 * abs(y - x) < 2**70


def check():
    # After four intervals, add 4 minutes, 8 grams and 8 Wh to close
    # the second load. The following interval opens a fresh one.
    state, steps, _ = generate(4, 0)
    assert state == (35, 746, 764, 1, 39, 754, 772)
    assert direct(state, steps, 0) == state
    assert direct(state, steps, 1) == (0, 0, 0, 2, 78, 1508, 1544)
    assert direct(state, steps, 2) == (5, 40, 120, 2, 78, 1508, 1544)
    for base in (0, 285, 1745, 15355):
        original, program, _ = generate(base, 0)
        for offset in range(5):
            opening, rotation, _ = generate(base + offset, 0)
            assert rotation == program[offset:] + program[:offset]
            assert opening == generic(original, program, offset)
            check_powers(rotation)
            for ticks in (0, 1, 4, 5, 6, 9, 10, 11):
                check_case(base + offset, ticks)
    rng = Random(6017)
    for _ in range(256):
        check_case(rng.randint(-1000000, 1000000), rng.randrange(42))


if __name__ == "__main__":
    check()
