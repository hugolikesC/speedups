"""Differential tests and long-run formulas for ordinary scheduled updates."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def literal(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        outputs = []
        for row in schedule[position]:
            value = row[-1]
            for j in range(len(state)):
                value += row[j] * state[j]
            outputs.append(value)
        state = tuple(outputs)
        position += 1
        if position == len(schedule):
            position = 0
    return state


def verify(state, schedule, ticks, expected=None):
    size = len(state)
    assert 1 <= size <= 16 and 1 <= len(schedule) <= 16 and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == size
        for row in step:
            assert type(row) is tuple and len(row) == size + 1
            assert all(type(c) is int and abs(c) <= 1_000_000 for c in row)
    if expected is None:
        assert ticks < 250
        expected = literal(state, schedule, ticks)
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def random_job(seed):
    rng = Random(seed)
    size = rng.randint(1, 8)
    period = rng.randint(1, 6)
    state = tuple(rng.randint(-50, 50) for _ in range(size))
    kind = seed % 6
    priority = list(range(size))
    rng.shuffle(priority)
    reset = rng.randrange(period)
    schedule = []
    for day in range(period):
        route = list(range(size))
        rng.shuffle(route)
        step = []
        for i in range(size):
            row = [0] * size
            bias = rng.randint(-8, 8)
            if kind == 0:
                # A complete reset in each cycle bounds arbitrary dense steps.
                if day != reset:
                    row = [rng.choice((-3, -1, 1, 2)) for _ in range(size)]
            elif kind in (1, 2):
                # A common permuted order bounds growth without requiring
                # the input itself to look triangular.
                for j in range(size):
                    if priority[j] < priority[i] and (kind == 1 or rng.randrange(4) == 0):
                        row[j] = rng.choice((-2, -1, 1, 2))
                row[i] = rng.choice((-1, 0, 1)) if kind == 1 else 1
                if kind == 2 and rng.randrange(2):
                    bias = 0
            elif kind == 3:
                row[route[i]] = rng.choice((-1, 1))
            elif kind == 4:
                # Simultaneous overwrites with repeated sources, constants
                # and occasional row copies.
                if rng.randrange(4):
                    row[rng.randrange(size)] = rng.choice((-1, 1))
            else:
                row[i] = 1
                if i != route[0]:
                    bias = 0
                elif priority[i]:
                    row[priority.index(priority[i] - 1)] = rng.choice((-1, 1))
            step.append(tuple(row) + (bias,))
        schedule.append(tuple(step))
    ticks = rng.choice((0, 1, period, period + 1, 3 * period, rng.randint(2, 115),
                        rng.randint(4, 21) * period + rng.randrange(period)))
    return state, tuple(schedule), ticks


def examples():
    # Each scalar product is 1, -1 or zero, with offsets and partial periods.
    for schedule in ((((-1, 7),), ((-1, -3),)), (((-1, -1),), ((1, 8),)),
                     (((3, 5),), ((0, -2),), ((-5, 4),))):
        for ticks in range(15):
            verify((-3,), schedule, ticks)

    swap = ((0, 1, 0), (1, 0, 0))
    shift = ((1, 0, 3), (0, 1, -2))
    order = (swap, shift, swap)
    for ticks in range(31):
        verify((7, -9), order, ticks)
    verify((7, -9), order, 10**15, (-9 + 3 * (10**15 // 3), 7 - 2 * (10**15 // 3)))

    # Repeated summation gives falling binomial coefficients.
    step = ((1, 0, 0, 0, 3), (1, 1, 0, 0, 0), (0, 1, 1, 0, 0), (0, 0, 1, 1, 0))
    start = (5, -3, 2, -7)
    n = 10**15
    expected = tuple(sum(([3] + list(start))[i + 1 - k] * comb(n, k)
                         for k in range(i + 2)) for i in range(4))
    verify(start, (step,), n, expected)

    # Two swaps translate the first two fields by seven. One swap remains.
    step = ((0, 1, 0, 2), (1, 0, 0, 5), (0, 0, 1, -4))
    n = 10**15 - 1
    verify((3, 9, 1), (step,), n, (11 + 7 * (n // 2), 8 + 7 * (n // 2), 1 - 4 * n))

    # N is twice the outer product of ones and alternating signs. N*N is zero,
    # so (-I + N)^k = (-1)^k (I - k N). All rows are dense.
    start = tuple(range(16))
    signs = (1, -1) * 8
    step = tuple(tuple(2 * signs[j] - int(i == j) for j in range(16)) + (0,)
                 for i in range(16))
    n = 10**15 - 3
    verify(start, (step,), n, tuple(-x - 16 * n for x in start))
    for ticks in (4, 19, 21, 51):
        verify(start, (step,), ticks)

    # A dense alternating quadratic survives both first-difference tests.
    # Relative to the fixed point (5, -2, 3), a period maps by -I + N.
    # For e = (1, 0, 0), Ne = (8, 14, -4), N^2 e = (-12, -12, -12)
    # and N^3 e = 0. Run an even number of periods then swap once more.
    exchange = ((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0))
    mix = ((-6, 7, -2, -36), (-11, 14, -4, -82), (2, -4, 1, 24))
    for ticks in (12, 17, 39, 200):
        verify((6, -2, 3), (exchange, mix), ticks)
    n = 499_999_999_999_998
    q = 12 * comb(n, 2)
    verify((6, -2, 3), (exchange, mix), 2 * n + 1,
           (-2 - 14 * n - q, 6 - 8 * n - q, 3 + 4 * n - q))

    # Periods of disjoint rotation blocks combine into a longer orbit.
    n = 10**15 - 29
    permutation = []
    rotated = []
    for base, length in ((0, 4), (4, 5), (9, 7)):
        for i in range(length):
            permutation.append(base + (i + 1) % length)
            rotated.append(start[base + (i + n) % length])
    rotation = tuple(tuple(int(j == k) for j in range(16)) + (0,) for k in permutation)
    verify(start, (rotation,), n, tuple(rotated))
    verify(start, (rotation,) * 16, 113)

    # Sixteen simultaneous counter updates reach the dimension bound.
    step = tuple(tuple(int(j == i or j + 1 == i) for j in range(16)) + (int(i == 0),)
                 for i in range(16))
    n = 10**15
    verify((0,) * 16, (step,), n, tuple(comb(n, k) for k in range(1, 17)))
    verify((1_000_000,), (((-1, -1_000_000),),), n, (1_000_000,))


def check():
    for seed in range(480):
        verify(*random_job(seed))
    examples()
    print("480 random schedules, explicit boundaries and eight long jobs passed")


if __name__ == "__main__":
    check()
