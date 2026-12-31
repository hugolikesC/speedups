"""Independent tick-by-tick oracle and analytically solvable long runs."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def tick(state, rule):
    result = []
    for row in rule:
        next_value = row[len(state)]
        for j, old in enumerate(state):
            next_value += old * row[j]
        result.append(next_value)
    return tuple(result)


def check(state, schedule, ticks, expected):
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def random_job(seed):
    rng = Random(seed)
    dimension = 16 if seed in (21, 42) else rng.randint(1, 7)
    period = 16 if seed in (14, 38) else rng.randint(1, 6)
    state = tuple(rng.randint(-100, 100) for _ in range(dimension))
    mode = seed % 5
    rank = list(range(dimension))
    rng.shuffle(rank)
    signs = (-1, 1)
    u = [rng.choice(signs) for _ in rank]
    v = u[:-1] + [-(dimension - 1) * u[-1]]
    reset = rng.randrange(period)
    rules = []
    for phase in range(period):
        order = list(range(dimension))
        rng.shuffle(order)
        scale = rng.choice((-2, -1, 1, 2))
        rule = []
        for i in range(dimension):
            row = [0] * dimension
            if mode == 0:
                # Simultaneous signed permutations.
                row[order[i]] = rng.choice(signs)
            elif mode == 1:
                # Sparse copies can fan out, vanish, or form cycles.
                if rng.randrange(4):
                    row[rng.randrange(dimension)] = rng.choice(signs)
            elif mode == 2:
                # Dense products are bounded by a complete reset each period.
                if phase != reset:
                    row = [rng.choice((-2, -1, 1, 2)) for _ in rank]
            elif mode == 3:
                # In a fixed, shuffled basis, the diagonal is at most one
                # in magnitude, so repeated periods grow polynomially.
                row[i] = rng.choice((-1, 0, 1, 1))
                for j in range(dimension):
                    if rank[j] > rank[i] and rng.randrange(2):
                        row[j] = rng.randint(-3, 3)
            else:
                # A dense shear. The outer product squares to zero since
                # sum(u[j] * v[j]) vanishes by construction.
                row = [scale * u[i] * x for x in v]
                row[i] += 1
            row.append(rng.randint(-40, 40))
            rule.append(tuple(row))
        rules.append(tuple(rule))
    return state, tuple(rules), rng.randint(3, 65)


def short_jobs():
    for seed in range(450):
        state, schedule, extra = random_job(seed)
        period = len(schedule)
        targets = {0, 1, period - 1, period, period + 1, 3 * period,
                   4 * period - 1, 4 * period, 6 * period,
                   extra, (len(state) + 5) * period + period - 1}
        current, phase = state, 0
        for t in range(max(targets) + 1):
            if t in targets:
                check(state, schedule, t, current)
            current = tick(current, schedule[phase])
            phase += 1
            if phase == period:
                phase = 0


def long_jobs():
    horizon = 10**15
    # Simultaneous Pascal updates, including a translation in the first row.
    d = 16
    step = tuple(tuple(int(j == i or j == i - 1) for j in range(d)) + (int(i == 0),)
                 for i in range(d))
    check((0,) * d, (step,), horizon, tuple(comb(horizon, k) for k in range(1, d + 1)))

    # Full periods add the old y and 4 to x, then add 3 to y. One
    # remaining shear adds the new y without the following translation.
    shear = ((1, 1, 0), (0, 1, 0))
    shift = ((1, 0, 4), (0, 1, 3))
    q = (horizon - 1) // 2
    y = -1 + 3 * q
    check((2, -1), (shear, shift), 2 * q + 1, (2 + 3 * q + 3 * comb(q, 2) + y, y))

    # The first two updates consume the opening values, then 7 per tick.
    reset = ((0, 1, 0, 0), (0, 0, 0, 7), (1, 0, 1, 0))
    check((4, -3, 10), (reset,), horizon, (7, 7, 11 + 7 * (horizon - 2)))

    # A translating swap adds four to both fields every two ticks.
    swap = ((0, 1, 1), (1, 0, 3))
    check((-5, 7), (swap,), 2 * q + 1, (8 + 4 * q, -2 + 4 * q))
    check((-5, 7), (swap,), 2 * q, (-5 + 4 * q, 7 + 4 * q))

    # Two rotating blocks have a joint cycle of 15, longer than the probe.
    # The horizon below advances four places beyond whole cycles.
    indices = (1, 2, 0, 4, 5, 6, 7, 3)
    rotation = tuple(tuple(int(j == i) for j in range(8)) + ((2 if i < 3 else -3),)
                     for i in indices)
    n = 15 * 60_000_000_000_000 + 4
    expected = tuple(x + 2 * n for x in (1, 2, 0)) + tuple(
        x - 3 * n for x in (50, 10, 20, 30, 40))
    check((0, 1, 2, 10, 20, 30, 40, 50), (rotation,), n, expected)

    # Four quarter turns restore the starting point.
    turn = ((0, -1, 3), (1, 0, -1))
    check((4, 1), (turn,), horizon - 1, (2, -1))

    # These noncommuting phases reduce to (b, c, d, -a, z+3) per period.
    # The linear part repeats after eight periods, while z keeps drifting.
    start = ((1, 1, 0, 0, 0, 5), (0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0),
             (0, 0, 0, 1, 0, 0), (0, 0, 0, 0, 1, 4))
    finish = ((0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (0, 0, 0, 1, 0, 0),
              (-1, 1, 0, 0, 0, 5), (0, 0, 0, 0, 1, -1))
    q = 8 * 50_000_000_000_000 + 3
    check((1, 2, 4, -2, 7), (start, finish), 2 * q + 1, (2, -1, -2, -4, 11 + 3 * q))
    check((3,), (((1, 1_000_000),),), horizon, (3 + horizon * 1_000_000,))
    check((-8,), (((-1, 13),),), horizon - 1, (21,))
    check((1,), (((0, -42),),), horizon, (-42,))


if __name__ == "__main__":
    short_jobs()
    long_jobs()
    print("Passed 450 seeded schedules and 11 analytical long runs.")
