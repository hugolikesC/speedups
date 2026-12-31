"""Exact schedule checks against literal simultaneous updates and formulas."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    assert ticks <= 256
    for tick in range(ticks):
        updated = []
        for row in schedule[tick % len(schedule)]:
            value = row[-1]
            for j, current in enumerate(state):
                value += current * row[j]
            updated.append(value)
        state = tuple(updated)
    return state


def verify(state, schedule, ticks, expected=None):
    d = len(state)
    assert 1 <= d <= 16 and 1 <= len(schedule) <= 16 and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert len(step) == d
        for row in step:
            assert len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    if ticks <= 256:
        literal = simulate(state, schedule, ticks)
        assert expected is None or literal == expected, (literal, expected)
        expected = literal
    assert expected is not None
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and len(result) == d and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, result, expected)


def random_case(seed):
    rng = Random(seed)
    d = rng.randint(1, 7)
    period = rng.randint(1, 6)
    start = tuple(rng.randint(-9, 9) for _ in range(d))
    schedule = []
    style = seed % 7
    for phase in range(period):
        rows = []
        permutation = list(range(d))
        rng.shuffle(permutation)
        for i in range(d):
            if style == 0:
                coefficients = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
            elif style == 1:
                coefficients = [rng.choice((-1, 0, 0, 0, 0, 2)) for _ in range(d)]
            elif style == 2:
                coefficients = [0] * d
                if phase != period // 2:
                    coefficients[rng.randrange(d)] = rng.choice((-1, 1, 2))
            elif style == 3:
                coefficients = [0] * d
                coefficients[permutation[i]] = rng.choice((-1, 1))
            elif style == 4:
                coefficients = [0] * i + [1] + [rng.randint(-2, 2) for _ in range(d - i - 1)]
            elif style == 5:
                coefficients = [rng.randint(-2, 2) for _ in range(d)]
                if i == phase % d:
                    coefficients = [0] * d
            else:
                coefficients = [0] * d
                coefficients[i] = 1
            rows.append(tuple(coefficients) + (rng.randint(-7, 7),))
        schedule.append(tuple(rows))
    horizon = (0, 1, period - 1, period, period + 1, 3 * period, 6 * period + 1,
               rng.randint(9, 39), rng.randint(40, 100), 19 * period + period // 2)
    return start, tuple(schedule), horizon[seed % len(horizon)]


def examples():
    swap = ((0, 1, 5), (1, 0, -2))
    mix = ((1, 1, 0), (0, 1, 3))
    verify((3, -4), (swap, mix), 1, (1, 1))
    verify((3, -4), (swap, mix), 2, (2, 4))
    verify((3, -4), (mix, swap), 2, (4, -3))
    verify((3, -4), (swap, mix), 3, (9, 0))
    for scale in (-4, -1, 0, 1, 3):
        for ticks in (0, 1, 2, 5, 63, 180):
            verify((1_000_000,), (((scale, -7),), ((2, 5),)), ticks)
    # The first coordinate appears fixed for many steps. Others change
    # immediately, and only the whole vector can justify a jump.
    d = 16
    step = tuple(tuple(int(j in (i, i + 1)) for j in range(d)) + (int(i == d - 1),)
                 for i in range(d))
    for ticks in (1, 6, 7, 15, 16, 17, 18, 23, 113, 10**15):
        verify((0,) * d, (step,), ticks, tuple(comb(ticks, d - i) for i in range(d)))
    # Maximum period, with simultaneous nontrivial permutations and signs.
    schedule = []
    for k in range(16):
        rows = []
        for i in range(16):
            row = [0] * 16
            row[(k + 3 * i) % 16] = -1 if i % 3 == 0 else 1
            rows.append(tuple(row) + (k - 2 * i,))
        schedule.append(tuple(rows))
    for ticks in (0, 1, 15, 16, 17, 47, 48, 49, 241):
        verify(tuple(range(16)), tuple(schedule), ticks)


def analytic():
    # A period takes (x,y) to (x+y+5,y+2). One more translation follows.
    t = 10**15
    schedule = (((1, 0, 2), (0, 1, 3)), ((1, 1, 0), (0, 1, 0)),
                ((1, 0, 0), (0, 1, -1)))
    q = t // 3
    verify((-3, 4), schedule, t, (-3 + 9*q + q*(q-1) + 2, 4 + 2*q + 3))

    # One reset, then a constant change in the second field.
    reset = ((0, 0, 0, -3), (1, 1, 0, 0), (0, 1, 1, 1))
    k = t - 1
    verify((9, 2, -1), (reset,), t, (-3, 11 - 3*k, 2 + 12*k - 3*k*(k-1)//2))

    # The state drifts forever while its increments repeat every four steps.
    rotate = ((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 5))
    verify((7, -3, 4), (rotate,), t - 3, (3, 7, 4 + 5*(t-3)))

    # A period negates a shear. Neither increments nor differences settle.
    shear = ((1, 1, 0), (0, 1, 1))
    negate = ((-1, 0, 0), (0, -1, 1))
    q = (t - 1) // 2
    verify((-7, 11), (shear, negate), t - 1, (7 - 11*(q+1), -10))

    # A changing sign hides a quadratic on each phase. Test both phases,
    # including the case with too few samples for a certified stride jump.
    alternating = ((-1, -1, 0, 0), (0, -1, -1, 0), (0, 0, -1, 0))
    for ticks in (10, 11, 65, 66, t - 1, t):
        sign = -1 if ticks & 1 else 1
        verify((3, -5, 2), (alternating,), ticks,
               (sign * (3 - 5*ticks + 2*comb(ticks, 2)),
                sign * (-5 + 2*ticks), 2*sign))

    # Two rings with joint period 15 and independent translations.
    start = (1, 2, 8, 5, 6, 3, 0, 9)
    rows, expected = [], []
    for base, length, shift in ((0, 3, 2), (3, 5, -3)):
        for i in range(length):
            row = [0] * 8
            row[base + (i + 1) % length] = 1
            rows.append(tuple(row) + (shift,))
            expected.append(start[base + (i + t) % length] + t * shift)
    verify(start, (tuple(rows),), t, tuple(expected))
    verify((-6,), (((-1, 2),), ((-1, 9),)), t, (-6 + 7 * (t // 2),))


if __name__ == "__main__":
    for seed in range(840):
        verify(*random_case(seed))
    examples()
    analytic()
    print("840 random schedules, order and boundary checks, and analytical long runs passed.")
