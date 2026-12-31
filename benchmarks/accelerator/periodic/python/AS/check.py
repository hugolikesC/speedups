"""Check complete state tuples by literal simulation and independent formulas."""

import sys
from itertools import product
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def direct(state, schedule, ticks):
    assert ticks <= 512
    current = list(state)
    for t in range(ticks):
        future = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for j, previous in enumerate(current):
                value += row[j] * previous
            future.append(value)
        current = future
    return tuple(current)


def check(state, schedule, ticks, expected=None):
    if expected is None:
        expected = direct(state, schedule, ticks)
    got = advance(state, schedule, ticks)
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == expected, (state, schedule, ticks, got, expected)


def random_step(rng, d, family):
    indices = list(range(d))
    rng.shuffle(indices)
    rows = []
    for i in range(d):
        a = [0] * d
        bias = rng.randint(-7, 7)
        if family == 0:
            a = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
        elif family == 1:
            for _ in range(rng.randrange(1, 4)):
                a[rng.randrange(d)] = rng.randint(-3, 3)
        elif family == 2:
            # Every output reads from the old tuple, even in a long cycle.
            a[indices[i]] = rng.choice((-1, 1))
        elif family == 3:
            a[rng.randrange(d)] = rng.choice((-2, -1, 0, 1, 2))
        elif family == 4:
            a[i] = 1
            for j in range(i):
                a[j] = rng.randint(-1, 1)
        elif family == 5:
            # A full reset with offsets, some equal to zero.
            if rng.randrange(2):
                bias = 0
        elif family == 6:
            a[i] = 1
            if i and i % 2:
                a[i - 1] = rng.choice((-1, 1))
            elif not i:
                bias = 0
        else:
            if rng.randrange(3):
                a[i] = rng.choice((-1, 1))
                bias = 0
        rows.append(tuple(a) + (bias,))
    return tuple(rows)


def randomized():
    rng = Random(908529)
    for trial in range(720):
        d = 16 if trial % 97 == 0 else rng.randint(1, 7)
        length = 16 if trial % 41 == 0 else rng.randint(1, 7)
        state = tuple(rng.randrange(-35, 36) for _ in range(d))
        family = trial % 9
        kinds = [family] * length
        if family == 5:
            kinds = [rng.randrange(5) for _ in range(length)]
            kinds[rng.randrange(length)] = 5
        elif family == 8:
            kinds = [rng.randrange(8) for _ in range(length)]
        schedule = tuple(random_step(rng, d, k) for k in kinds)
        tail = rng.randrange(1, length) if length > 1 else 0
        count = (0, 1, tail, length, length + tail, 2 * length + tail,
                 3 * length, 4 * length + tail, rng.randint(5, 20) * length + tail,
                 rng.randint(5, 21) * length, 77)[trial % 11]
        check(state, schedule, count)


def small_structures():
    # Exhaust every pair of signed two-field rows at several period counts.
    for a, b, c, d in product((-1, 0, 1), repeat=4):
        step = ((a, b, 2), (c, d, -3))
        for t in (4, 5, 18, 31):
            check((3, -4), (step,), t)
    flip = ((0, 1, 0), (1, 0, 0))
    add = ((1, 1, 5), (0, 1, -7))
    check((2, 9), (flip, add), 2, (16, -5))
    check((2, 9), (add, flip), 2, (2, 16))
    check((1_000_000, -1_000_000),
          (((-1_000_000, 2, 9), (1, 1_000_000, -1_000_000)),), 121)
    check((2,), (((-3, 7),), ((2, 1),)), 183)
    check((-1_000_000,), (((0, 7),), ((-1, 5),)), 10**15, (-2,))


def analytic():
    horizon = 10**15
    # Repeated prefix accumulation gives Pascal's recurrence.
    d = 16
    pascal = tuple(tuple(int(j == i or j == i - 1) for j in range(d))
                   + (int(i == 0),) for i in range(d))
    check((0,) * d, (pascal,), horizon, tuple(comb(horizon, i) for i in range(1, d + 1)))

    # Two coupled steps cancel each other's shears. The third field resets.
    first = ((1, 1, 0, 5), (0, 1, 0, -2), (1, 0, 1, 3))
    second = ((1, -1, 0, -1), (0, 1, 0, 7), (0, 0, 0, 11))
    periods = (horizon - 1) // 2
    check((2, 4, -3), (first, second), horizon - 1,
          (11 + 11 * periods, 2 + 5 * periods, 16 + 6 * periods))

    # A signed three-cycle gains four units every three steps in field zero.
    routes = ((0, 1, 0, 0, 0, 0, 3),
              (0, 0, -1, 0, 0, 0, 2),
              (-1, 0, 0, 0, 0, 0, 1),
              (2, 0, 0, 0, 0, 0, 7),
              (0, 0, 0, 5, 0, 0, -4),
              (0, 0, 0, 0, 0, 0, 9))

    def x(t):
        cycles, r = divmod(t, 3)
        return (7, 12, 3)[r] + cycles * 4

    for t in range(horizon - 2, horizon + 1):
        check((7, 9, 2, -8, 3, 0), (routes,), t,
              (x(t), x(t + 1) - 3, 5 - x(t + 2),
               2 * x(t - 1) + 7, 10 * x(t - 2) + 31, 9))

    # A three-cycle coupled to linear drift repeats its increments.
    rotate = ((0, 1, 0, 0), (-1, -1, 0, 0), (0, 0, 1, -7))
    # The quadratic counter makes the second difference repeat after three.
    mixed = ((0, 1, 0, 0, 0), (-1, -1, 0, 0, 0),
             (0, 0, 1, 0, 1), (0, 0, 1, 1, 0))
    for t in range(horizon - 2, horizon + 1):
        xy = ((2, -7), (-7, 5), (5, 2))[t % 3]
        check((2, -7, 15), (rotate,), t, xy + (15 - 7 * t,))
        check((2, -7, 3, 11), (mixed,), t, xy + (3 + t, 11 + 3*t + comb(t, 2)))

    # A coupled linear part squares to minus the identity.
    turn = ((1, 2, 1), (-1, -1, 5))
    for t in range(horizon - 3, horizon + 1):
        check((2, -3), (turn,), t, ((2, -3), (-3, 6), (10, 2), (15, -7))[t % 4])

    # No step is a reset on its own. The first two steps together erase all
    # inputs, including when the final period ends before the second step.
    reset = (((1, 1, 1), (1, 1, 4)), ((1, -1, 10), (-2, 2, -7)),
             ((1, 3, 4), (-1, 2, 6)), ((0, 1, 1), (1, 0, -1)))
    phases = ((-2, 7), (6, 9), (7, -1), (8, -3))
    for t in range(horizon - 3, horizon + 1):
        check((47, -13), reset, t, phases[t % 4])


def independent_cycles():
    # Each cycle omits the last coordinate, the negative sum of the others.
    # Append polynomial counters and a delay line that eventually clears.
    for cycles, degree, delay in (
        (((1, -1),), 8, 2),
        (((5, -2, -3),), 5, 1),
        (((1, 2, 4, 8, -15),), 3, 2),
        # Period 15 persists in every difference, longer than d+1. Neither
        # rotation disappears under squaring, so the fallback is necessary.
        (((1, 5, -6), (2, 3, 4, 5, -14)), 2, 0),
    ):
        n = sum(len(cycle) - 1 for cycle in cycles) + degree + delay
        fields = []
        rows = [[0] * (n + 1) for _ in range(n)]
        for cycle in cycles:
            start = len(fields)
            fields.extend(cycle[:-1])
            last = len(fields) - 1
            for i in range(start, last):
                rows[i][i + 1] = 1
            for j in range(start, last + 1):
                rows[last][j] = -1
        for k in range(degree):
            i = len(fields)
            rows[i][i] = rows[i][i - 1 if k else -1] = 1
            fields.append(0)
        for k in range(delay):
            i = len(fields)
            if k:
                rows[i][i - 1] = 1
            fields.append(8 + k)
        state, schedule = tuple(fields), (tuple(map(tuple, rows)),)
        for t in (n + 2, 47, 10**15 - 23, 10**15):
            expected = []
            for cycle in cycles:
                expected.extend(cycle[(t + i) % len(cycle)] for i in range(len(cycle) - 1))
            expected.extend(comb(t, i) for i in range(1, degree + 1))
            expected.extend([0] * delay)
            if t <= 47:
                assert direct(state, schedule, t) == tuple(expected)
            check(state, schedule, t, tuple(expected))


if __name__ == "__main__":
    randomized()
    small_structures()
    analytic()
    independent_cycles()
    print("Passed 720 random schedules, 81 signed linear parts and analytic long runs.")
