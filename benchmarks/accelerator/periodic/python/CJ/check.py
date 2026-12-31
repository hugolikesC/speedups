"""Independent simultaneous simulation and analytical checks for long runs."""

from itertools import product
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        next_state = []
        for row in schedule[phase]:
            value = row[-1]
            for j in range(len(state)):
                value += row[j] * state[j]
            next_state.append(value)
        state = tuple(next_state)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def verify(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def random_job(seed):
    rng = Random(seed)
    family = seed % 6
    d = rng.randint(1, 7)
    p = rng.randint(1, 6)
    if family == 2:
        p = max(2, p)
    if family == 3:
        d = 2 * rng.randint(1, 4)
    state = tuple(rng.randint(-15, 15) for _ in range(d))
    order = list(range(d))
    rng.shuffle(order)
    reset = rng.randrange(p)
    u = [rng.choice((-1, 1)) for _ in range(d)]
    v = [x if j < d // 2 else -x for j, x in enumerate(u)]
    steps = []
    for phase in range(p):
        perm = list(range(d))
        rng.shuffle(perm)
        signs = [rng.choice((-1, 1)) for _ in range(d)]
        rows = []
        for i in range(d):
            row = [0] * d
            if family == 0:
                # Unit diagonal under one common reordering of the fields.
                row[i] = 1
                for j in range(d):
                    if order[j] < order[i]:
                        row[j] = rng.choice((-1, 0, 0, 1))
            elif family == 1:
                row[perm[i]] = signs[i]
            elif family == 2:
                # One complete reset bounds all products of dense steps.
                if phase != reset:
                    row = [rng.choice((-3, -2, -1, 1, 2)) for _ in range(d)]
            elif family == 3:
                # Conjugate signed permutations by I + u*v^T. Its inverse
                # is I - u*v^T because the dot product of u and v is zero.
                for j in range(d):
                    row[j] = sum(((i == k) + u[i] * v[k]) * signs[k]
                                 * ((perm[k] == j) - u[perm[k]] * v[j])
                                 for k in range(d))
            elif family == 4:
                if rng.randrange(5):
                    row[rng.randrange(d)] = signs[i]
            else:
                row[i] = rng.choice((-1, 0, 1, 1))
                for j in range(d):
                    if order[j] < order[i]:
                        row[j] = rng.randint(-2, 2)
            rows.append(tuple(row) + (rng.randint(-5, 5),))
        steps.append(tuple(rows))
    return state, tuple(steps), rng.randrange(p)


def random_checks():
    for seed in range(420):
        state, schedule, tail = random_job(seed)
        p = len(schedule)
        horizon = (2 * len(state) + 5) * p + tail
        queries = (0, 1, p - 1, p, p + 1, 2 * p, 3 * p + tail, horizon)
        if seed % 6 in (3, 5):
            # Cross the paired-period retry threshold with either parity.
            queries += ((4 * len(state) + 7) * p + tail, (4 * len(state) + 8) * p + tail)
        for ticks in queries:
            verify(state, schedule, ticks, simulate(state, schedule, ticks))


def copy_checks():
    # Seven possibilities per field, a reset or either sign of three sources.
    rows = [(0, 0, 0)]
    for source in range(3):
        for sign in (-1, 1):
            rows.append(tuple(sign if j == source else 0 for j in range(3)))
    for linear in product(rows, repeat=3):
        step = tuple(row + (bias,) for row, bias in zip(linear, (-8, 0, 5)))
        for ticks in (13, 24):
            start = (-4, 9, 2)
            verify(start, (step,), ticks, simulate(start, (step,), ticks))


def short_checks():
    # Noncommuting steps and a simultaneous swap.
    swap = ((0, 1, 0), (1, 0, 0))
    shift = ((1, 0, 5), (0, 1, 0))
    verify((3, -2), (swap, shift), 2, (3, 3))
    verify((3, -2), (shift, swap), 2, (-2, 8))
    # Sixteen phases with different offsets and a two-coordinate sparse change.
    schedule = tuple(((1, 0, 0, 0, i), (0, 1, 0, 0, 0),
                      (1, 0, 1, 0, -i), (0, 0, 0, 1, 0)) for i in range(16))
    for ticks in (0, 16, 17, 47, 48, 55, 127):
        verify((1, 2, 3, 4), schedule, ticks, simulate((1, 2, 3, 4), schedule, ticks))


def long_checks():
    n = 10**15
    # The running sums are consecutive entries in Pascal's triangle.
    d = 16
    step = tuple(tuple(int(i == j or i == j + 1) for j in range(d)) + (int(i == 0),)
                 for i in range(d))
    verify((0,) * d, (step,), n, tuple(comb(n, k) for k in range(1, d + 1)))

    # A period maps (x,y,z) to (x+2,y+1,4). Two individual steps remain.
    schedule = (((1, 0, 0, 2), (1, 1, 0, 0), (0, 0, 1, 1)),
                ((1, 0, 0, 0), (0, 1, 0, 3), (0, 0, 0, 0)),
                ((1, 0, 0, 0), (-1, 1, 0, 0), (0, 0, 1, 4)))
    q = (n - 4) // 3
    x, y = 3 + 2 * q, -4 + q
    verify((3, -4, 7), schedule, 3 * q + 2, (x + 2, y + x + 3, 0))

    # Three iterations reflect the first three fields. Six restore them.
    signed = ((0, 1, 0, 0, 3), (0, 0, 1, 0, -2),
              (-1, 0, 0, 0, 5), (1, 0, 0, 0, 7))
    verify((8, -3, 11, 100), (signed,), n, (6, -9, 7, 5))

    # A positive cycle adds five to each coordinate every three steps.
    turns = 10**14
    cycle = ((0, 1, 0, 2), (0, 0, 1, -1), (1, 0, 0, 4))
    verify((7, 8, 13), (cycle,), 3 * turns + 2,
           (14 + 5 * turns, 10 + 5 * turns, 14 + 5 * turns))

    # One period sends (x,y,z) to (y,-x-y,z+1+y). Three add three to z.
    # Apply two more complete periods and a final swap with increment.
    schedule = (((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 1)),
                ((1, 0, 0, 0), (-1, -1, 0, 0), (1, 0, 1, 0)))
    verify((4, -9, 8), schedule, 2 * (3 * turns + 2) + 1, (4, 5, 7 + 3 * turns))
    verify((-1_000_000,), (((-1, 1_000_000),),), n - 1, (2_000_000,))

    # Two steps preserve x and add 2 - 2*x to y.
    alternating = ((-1, 0, 2), (1, -1, 5))
    x, y = 7, 3
    delta = 2 - 2 * x
    assert simulate((x, y), (alternating,), 2) == (x, y + delta)
    verify((x, y), (alternating,), n, (x, y + (n // 2) * delta))


if __name__ == "__main__":
    short_checks()
    copy_checks()
    random_checks()
    long_checks()
    print("Short checks, 343 copy patterns, 420 random schedules and seven large identities passed")
