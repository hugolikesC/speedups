"""Differential and analytical checks for repeated simultaneous updates."""

from math import comb
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import advance


def direct(state, schedule, ticks):
    current = list(state)
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        following = []
        for row in step:
            total = row[-1]
            for j in range(len(current)):
                total += row[j] * current[j]
            following.append(total)
        current = following
    return tuple(current)


def check(state, schedule, ticks, expected=None):
    if expected is None:
        assert ticks <= 200
        expected = direct(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, expected, actual)


def random_schedules():
    rng = Random(293971)
    for case in range(480):
        n = rng.randint(1, 8)
        length = rng.randint(1, 6)
        state = tuple(rng.randint(-12, 12) for _ in range(n))
        schedule = []
        for _ in range(length):
            style = case % 6
            if style == 5:
                style = rng.randrange(5)
            order = list(range(n))
            rng.shuffle(order)
            rows = []
            for i in range(n):
                bias = rng.randint(-5, 5)
                if style == 0:
                    coefficients = [rng.choice((-2, -1, 1, 2)) for _ in range(n)]
                elif style == 1:
                    coefficients = [0] * n
                    coefficients[rng.randrange(n)] = rng.choice((-2, -1, 1, 2))
                    coefficients[rng.randrange(n)] += rng.choice((-1, 0, 1))
                elif style == 2:
                    coefficients = [0] * n
                elif style == 3:
                    coefficients = [0] * n
                    coefficients[order[i]] = 1
                    bias = 0
                else:
                    coefficients = [rng.choice((-1, 0, 0, 1)) for _ in range(n)]
                rows.append(tuple(coefficients) + (bias,))
            schedule.append(tuple(rows))
        ticks = rng.randrange(100)
        if case % 23 == 0:
            ticks = 0
        elif length > 1 and case % 4 == 1:
            ticks = length * rng.randrange(2, 16) + rng.randrange(1, length)
        check(state, tuple(schedule), ticks)


def boundaries():
    # The first step loses a coordinate. Rotating the schedule cannot rely on
    # being able to invert the prefix.
    state = (-4, 11)
    schedule = (
        ((1, 1, 2), (0, 0, 3)),
        ((0, 1, 0), (1, 0, -1)),
        ((1, 0, 4), (0, -1, 2)),
    )
    for t in range(46):
        check(state, schedule, t)
    for coefficient in (-1000000, -2, -1, 0, 1, 2, 1000000):
        scalar = (((coefficient, 9),), ((-1, -1000000),), ((1, 23),))
        for t in (0, 1, 2, 3, 4, 7, 8, 11, 31, 38):
            check((-1000000,), scalar, t)

    # Both maximum dimensions with dense, signed rows and all prefix sizes.
    rng = Random(677)
    full = tuple(tuple(tuple(rng.choice((-1, 1)) for _ in range(17))
                       for _ in range(16)) for _ in range(16))
    for t in range(80, 96):
        check(tuple(range(-8, 8)), full, t)

    # A transient followed by a quadratic, and a signed alternating term.
    transient = (((0, 0, 0, 6), (1, 1, 0, 1), (0, 1, 1, -2)),)
    alternating = (((1, 1, 1, 0), (0, 1, 0, 2), (0, 0, -1, 0)),)
    for t in range(32):
        check((3, -5, 7), transient, t)
        check((3, -5, 7), alternating, t)


def large_jobs():
    horizon = 10 ** 15
    # Every field receives the previous tick's lower-order binomial.
    n = 16
    chain = tuple(tuple(int(j == i or j + 1 == i) for j in range(n))
                  + (int(i == 0),) for i in range(n))
    check((0,) * n, (chain,), horizon, tuple(comb(horizon, i + 1) for i in range(n)))

    swap = ((0, 1, 0), (1, 0, 0))
    shift = ((1, 0, 3), (0, 1, -2))
    # A full period changes the first field by -2 and the second by 3.
    q = (horizon - 1) // 3
    check((-8, 5), (swap, shift, swap), horizon, (5 + 3 * q, -8 - 2 * q))
    check((-8, 5), (swap, shift, swap), horizon - 2,
          (5 + 3 * (q - 1) + 3, -8 - 2 * (q - 1) - 2))

    # The alternating offset cancels every other tick.
    t = horizon - 1
    alternating = (((1, 1, 1, 0), (0, 1, 0, 2), (0, 0, -1, 0)),)
    check((3, -5, 7), alternating, t, (3 - 5 * t + 2 * comb(t, 2) + 7, -5 + 2 * t, -7))

    # Around the fixed point (2, -3, 4), the update negates a triangular
    # chain. The signed quadratic does not settle during the probe.
    signed = (((-1, 0, 0, 4), (-1, -1, 0, -4), (0, -1, -1, 5)),)
    check((3, -5, 9), signed, t, (1, -1 - t, -1 + 2 * t - comb(t, 2)))

    # The two rotation lengths have joint period 35, beyond the probe.
    state = tuple(range(-6, 6))
    indices = (1, 2, 3, 4, 0, 6, 7, 8, 9, 10, 11, 5)
    rotate = tuple(tuple(int(j == src) for j in range(12)) + (0,) for src in indices)
    t = horizon - 123
    a, b = state[:5], state[5:]
    i, j = t % len(a), t % len(b)
    check(state, (rotate,), t, a[i:] + a[:i] + b[j:] + b[:j])

    reset = ((0, 0, -17), (0, 0, 23))
    check((11, 29), (reset, swap, shift), horizon, (-17, 23))
    check((8,), (((-1, 5),),), horizon - 1, (-3,))
    check((-9,), (((1, -7),),), horizon, (-9 - 7 * horizon,))


if __name__ == "__main__":
    random_schedules()
    boundaries()
    large_jobs()
