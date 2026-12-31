"""Independent checks for the repeating affine schedule."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        inputs = state + (1,)
        state = tuple(sum(a * x for a, x in zip(row, inputs)) for row in schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check(state, schedule, ticks, expected=None):
    if expected is None:
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def rows_with_bias(matrix, bias):
    return tuple(tuple(row) + (b,) for row, b in zip(matrix, bias))


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a*b for a, b in zip(row, col)) for col in columns) for row in left)


def random_schedule(rng, n, period, family):
    columns = range(n)
    if family == "dense":
        # P = I + uv' has inverse I - uv' since v'u = 0. All steps
        # share one change of basis from signed triangular matrices.
        u = [rng.choice((-1, 1)) for _ in columns]
        v = [rng.choice((-1, 1)) for _ in range(n - 1)]
        v.append(-sum(x * y for x, y in zip(u, v)) * u[-1])
        p = tuple(tuple(int(i == j) + u[i]*v[j] for j in columns) for i in columns)
        inverse = tuple(tuple(int(i == j) - u[i]*v[j] for j in columns) for i in columns)
    if family == "reset":
        reset = rng.randrange(period)
    schedule = []
    for phase in range(period):
        if family == "reset":
            weights = (0,) * n
            matrix = [weights if phase == reset else tuple(rng.randint(-2, 2) for _ in columns)
                      for _ in columns]
        elif family == "permutation":
            order = list(columns)
            rng.shuffle(order)
            matrix = [tuple(rng.choice((-1, 1)) if j == src else 0 for j in columns)
                      for src in order]
        else:
            matrix = [[0] * n for _ in columns]
            for i in columns:
                matrix[i][i] = rng.choice((-1, 0, 1, 1))
                for j in range(i + 1, n):
                    if family == "dense" or rng.randrange(5) == 0:
                        matrix[i][j] = rng.randint(-2, 2)
            if family == "dense":
                matrix = multiply(multiply(p, matrix), inverse)
        schedule.append(rows_with_bias(matrix, [rng.randint(-10, 10) for _ in columns]))
    return tuple(schedule)


def random_checks():
    rng = Random(30983)
    count = 0
    for family in ("dense", "sparse", "reset", "permutation"):
        for n in range(1, 17):
            for trial in range(7):
                period = rng.randint(1, 3) if trial in (4, 5) else rng.randint(2, 5)
                if trial == 6:
                    period = 16
                state = tuple(rng.randint(-99, 99) for _ in range(n))
                schedule = random_schedule(rng, n, period, family)
                ticks = (0, period - 1, 2*period, 5*period + 1, (2*n + 3)*period,
                         (2*n + 7)*period + period - 1, period + rng.randint(1, 15))[trial]
                check(state, schedule, ticks)
                count += 1
    return count


def analytic_checks():
    swap = ((0, 1, 7), (-1, 0, 3))
    check((11, -2), (swap,), 1, (5, -8))
    check((11, -2), (swap,), 2, (-1, -2))

    limit = 10**15
    check((-7,), (((-1, 11),), ((-1, 13),)), limit, (limit - 7,))
    check((4,), (((-1, 8),), ((0, -5),)), limit - 1, (13,))
    check((-3,), (((-1, 8),),), limit - 1, (11,))

    # Two swaps translate by (3, 4). Finish on the first swap.
    schedule = (((0, 1, 3), (1, 0, -2)), ((0, 1, 5), (1, 0, 1)))
    q = (limit - 1) // 2
    check((5, -7), schedule, 2*q + 1, (-7 + 4*q + 3, 5 + 3*q - 2))

    # A shift loses the initial values before the drift settles down.
    shift = ((0, 0, 0, 0, 1), (1, 0, 0, 0, 0),
             (0, 1, 0, 0, 0), (0, 0, 1, 1, 0))
    check((2, 3, 4, 0), (shift,), limit, (1, 1, 1, limit + 6))

    # Pascal's identity gives one increasing binomial coefficient per field.
    n = 16
    pascal = tuple(tuple(int(j in (i, i + 1)) for j in range(n + 1)) for i in range(n))
    check((0,) * n, (pascal,), limit, tuple(comb(limit, n - i) for i in range(n)))

    # Three independent rings return to their original alignment every 60 steps.
    rings = ((0, 1, 2), (3, 4, 5, 6), (7, 8, 9, 10, 11))
    initial = tuple(range(13))
    matrix = []
    expected = []
    cycles = 10**12
    for ring in rings:
        gain = (60 // len(ring)) * sum(i + 1 for i in ring)
        for i, source in zip(ring, ring[1:] + ring[:1]):
            matrix.append(tuple(int(j == source) for j in range(13)) + (i + 1,))
            expected.append(initial[source] + gain * cycles + i + 1)
    matrix.append((0,) * 13 + (19,))
    expected.append(19)
    check(initial, (tuple(matrix),), 60*cycles + 1, tuple(expected))

    # A = -I + N, with N having equal rows and N squared zero.
    # On odd ticks A^t x = -x + t*Nx.
    for n in (2, 3, 4, 5, 8, 16):
        v = (2,) * (n - 1) + (-2 * (n - 1),)
        dense = tuple(tuple(v[j] - int(i == j) for j in range(n)) + (0,) for i in range(n))
        initial = tuple(range(1, n + 1))
        t = limit - 37
        check(initial, (dense,), t, tuple(-x - t*n*(n - 1) for x in initial))

    # R(x, y) = (-y, x-y) has order three. Applying R to both pairs
    # and adding the rotated second pair to the first gives R^t(u+t*v).
    rotation = ((0, -1, 0, -1, 0), (1, -1, 1, -1, 0),
                (0, 0, 0, -1, 0), (0, 0, 1, -1, 0))
    t = 3 * 10**14 + 2
    check((1, -2, 3, 5), (rotation,), t, (2*t - 3, -1 - 3*t, 2, -3))

    # The leading constant coordinate must not hide quadratic growth in
    # the stride-two samples of a signed Jordan block. This needs powering.
    jordan = ((1, 0, 0, 0, 0), (0, -1, 1, 0, 0),
              (0, 0, -1, 1, 0), (0, 0, 0, -1, 0))
    t = limit - 1
    check((9, 1, 2, 3), (jordan,), t, (9, -1 + 2*t - 3*comb(t, 2), -2 + 3*t, -3))


if __name__ == "__main__":
    count = random_checks()
    analytic_checks()
    print(f"Checked {count} random schedules and the analytical examples.")
