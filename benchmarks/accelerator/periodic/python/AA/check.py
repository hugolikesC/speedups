"""Direct simulation on small jobs and independent formulas for long runs."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        fresh = []
        for row in schedule[position]:
            value = row[-1]
            for j in range(len(state)):
                value += row[j] * state[j]
            fresh.append(value)
        state = tuple(fresh)
        position += 1
        if position == len(schedule):
            position = 0
    return state


def check(state, schedule, ticks, expected=None):
    d = len(state)
    assert type(state) is tuple and 1 <= d <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    if expected is None:
        assert ticks <= 256
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, expected, actual)


def make_step(rng, d, kind):
    permutation = list(range(d))
    rng.shuffle(permutation)
    rows = []
    for i in range(d):
        row = [0] * d
        if kind == 0:
            row = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
        elif kind == 1:
            for _ in range(rng.randrange(3)):
                row[rng.randrange(d)] = rng.choice((-3, -1, 1, 2))
        elif kind == 2:
            row[permutation[i]] = rng.choice((-1, 1))
        elif kind == 3:
            row[i] = 1
            if i:
                row[rng.randrange(i)] = rng.choice((-2, -1, 1, 3))
        elif kind == 4:
            if i % 2:
                row[permutation[i]] = 1
        else:
            assert kind == 5  # Reset every field.
        rows.append(tuple(row) + (rng.randint(-9, 9),))
    return tuple(rows)


def random_checks():
    rng = Random(90917)
    for trial in range(720):
        d = 16 if trial % 47 == 0 else rng.randint(1, 8)
        length = 16 if trial % 41 == 0 else rng.randint(1, 8)
        state = tuple(rng.randint(-100, 100) for _ in range(d))
        kind = trial % 7
        schedule = tuple(make_step(rng, d, rng.randrange(6) if kind == 6 else kind)
                         for _ in range(length))
        if trial % 9 == 0 and length <= 8:
            schedule *= 2
        period = len(schedule)
        ticks = (0, 1, period - 1, period, period + 1, 2 * period,
                 2 * period + 1, 3 * period + 2, rng.randint(50, 150),
                 rng.randint(65, 170), rng.randint(100, 200))[trial % 11]
        check(state, schedule, ticks)


def boundaries():
    a = ((0, 1, 1), (1, 0, -1))
    b = ((1, 1, 2), (0, -1, 4))
    c = ((1, 1, 2), (0, -1, 3))
    check((2, -3), (a, b), 3, (4, 0))
    for schedule in ((a, b) * 8, (a, b) * 7 + (a, c), (a, b, c, b, a)):
        for ticks in range(32, 68):
            check((-3, 5), schedule, ticks)

    # Stable, alternating and growing one-field updates.
    for coefficient in (0, -1, 1):
        n = 10**15 - 1
        target = {0: -4, -1: -11, 1: 7 - 4 * n}[coefficient]
        check((7,), (((coefficient, -4),),), n, (target,))
    check((0,), (((-2, 3),),), 1023, (1 + 2**1023,))


def large_checks():
    # A fourth-order accumulation requires the general power path.
    n = 10**15
    ladder = ((1, 0, 0, 0, 1), (1, 1, 0, 0, 0),
              (0, 1, 1, 0, 0), (0, 0, 1, 1, 0))
    check((0, 0, 0, 0), (ladder,), n, tuple(comb(n, k) for k in range(1, 5)))

    # The second differences repeat after one transient and include drift.
    n = 10**15 - 1
    wheel = ((0, 1, 0, 1, 0, 0), (0, 0, 1, 1, 0, 0), (1, 0, 0, 1, 0, 0),
             (0, 0, 0, 1, 0, 1), (0, 0, 0, 0, 0, 7))
    start = (8, -4, 11, -5, 31)
    gain = comb(n, 2) - 5 * n
    answer = tuple(start[(i + n) % 3] + gain for i in range(3)) + (n - 5, 7)
    check(start, (wheel,), n, answer)

    # Three noncommuting steps together translate by (-5, 2).
    a = ((1, 1, 0), (0, 1, 1))
    b = ((1, -1, 0), (0, 1, 2))
    c = ((1, 0, -4), (0, 1, -1))
    q = 100000000000003
    check((13, -8), (a, b, c) * 5, 3 * q + 2, (13 - 5 * q - 1, -8 + 2 * q + 3))

    # Two simultaneous rotations have joint period 35, beyond the probe.
    n = 10**15 - 19
    start = tuple(range(12))
    sources = (1, 2, 3, 4, 0, 11, 5, 6, 7, 8, 9, 10)
    rotation = tuple(tuple(int(j == source) for j in range(12)) + (1 if i < 5 else -3,)
                     for i, source in enumerate(sources))
    answer = tuple((i + n) % 5 + n for i in range(5))
    answer += tuple(5 + (i - n) % 7 - 3 * n for i in range(7))
    check(start, (rotation,), n, answer)

    # Observe the three accumulators x, y, z as (x+y, y+z, x+y+z).
    # The two signed updates together increment x and add old x to y
    # and old y to z. An extra first update permutes those observations.
    a = ((0, 1, 0, 4), (0, 0, 1, -2), (1, 0, 0, 3))
    b = ((-1, 1, 1, 4), (1, 0, 1, -7), (0, 1, 1, 0))
    q = 499999999999999
    x, y, z = q, comb(q, 2), comb(q, 3)
    check((0, 0, 0), (a, b) * 3, 2 * q + 1, (y + z + 4, x + y + z - 2, x + y + 3))

    # Exactly 4096 bits in the first field and the largest coefficient.
    doubling = ((2, 0, 0), (1, 1, 0))
    check((1, 0), (doubling,), 4095, (1 << 4095, (1 << 4095) - 1))


if __name__ == "__main__":
    boundaries()
    random_checks()
    large_checks()
