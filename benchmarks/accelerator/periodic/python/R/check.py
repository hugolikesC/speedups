"""Check simultaneous updates by direct iteration and by independent identities."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def direct(state, schedule, ticks):
    for t in range(ticks):
        next_state = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for index, old in enumerate(state):
                value += row[index] * old
            next_state.append(value)
        state = tuple(next_state)
    return state


def check(state, schedule, ticks, expected=None):
    if expected is None:
        expected = direct(state, schedule, ticks)
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, result, expected)


def random_step(rng, d, kind):
    order = list(range(d))
    rng.shuffle(order)
    rows = []
    for i in range(d):
        coeffs = [0] * d
        if kind == 0:
            coeffs = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
        elif kind == 1:
            for _ in range(rng.randint(0, min(d, 3))):
                coeffs[rng.randrange(d)] = rng.randint(-2, 2)
        elif kind == 2:
            coeffs[order[i]] = 1
        elif kind == 3:
            coeffs[rng.randrange(d)] = rng.choice((-2, -1, 0, 1, 2))
        elif kind == 4:
            coeffs[i] = 1
        elif kind == 5:
            pass  # Whole-step reset.
        else:
            coeffs[i] = 1
            if i:
                coeffs[i - 1] = rng.choice((-1, 1))
        rows.append(tuple(coeffs) + (rng.randint(-7, 7),))
    return tuple(rows)


def random_jobs():
    rng = Random(719262)
    for trial in range(560):
        d = rng.randint(1, 7)
        period = rng.randint(1, 6)
        state = tuple(rng.randint(-12, 12) for _ in range(d))
        kind = trial % 8
        schedule = tuple(random_step(rng, d, rng.randrange(7) if kind == 7 else kind)
                         for _ in range(period))
        ticks = rng.randint(0, 97)
        check(state, schedule, ticks)
        if trial % 9 == 0:
            for ticks in (0, 1, period - 1, period, period + 1, 3 * period - 1, 5 * period + 1):
                check(state, schedule, ticks)

    state = tuple(range(16))
    schedule = tuple(random_step(rng, 16, j % 5) for j in range(16))
    check(state, schedule, 9)
    check(state, schedule, 95)


def structured():
    # A signed cycle with unequal gains and two fields downstream of it.
    start = (2, -1, 4, 9)
    signed = ((0, -3, 0, 0, 5), (0, 0, -1, 0, 1),
              (0, 1, 0, 0, 3), (6, 0, 0, 0, -4))
    for ticks in range(18):
        check(start, (signed,), ticks)
    for ticks in range(10**15 - 3, 10**15 + 1):
        # The two-cycle has order four. Two further updates fill the tail.
        check(start, (signed,), ticks, direct(start, (signed,), 2 + (ticks - 2) % 4))

    # Here each lap multiplies the input by -6.
    amplify = ((0, -2, 0, 3), (3, 0, 0, -2), (7, 0, 0, -10))
    for ticks in (7, 8, 19, 24, 49, 106):
        check((-2, 3, -4), (amplify,), ticks)

    # Squaring this coupled step gives (3*x+5, 3*y+2).
    coupled = ((1, 1, 1), (2, -1, 3))
    for ticks in (37, 50, 73, 301):
        check((3, -9), (coupled,), ticks)

    # The shear cancels only after composition, leaving a translation.
    first = ((1, 1, 3), (0, 1, -5))
    second = ((1, -1, 2), (0, 1, 1))
    laps = 10**15 // 2
    check((11, 19), (first, second), 2 * laps, (11 + 10 * laps, 19 - 4 * laps))

    # Check both sides of a reset, including a wrap into the final period.
    clear = ((0, 0, -7), (0, 0, 0))
    swap = ((0, 1, -1), (1, 0, 4))
    for plan in ((first, clear, swap, second), (clear, first, second, clear, swap)):
        for tail in range(len(plan)):
            check((1, -8), plan, 100000000003 * len(plan) + tail,
                  direct((1, -8), plan, len(plan) + tail))


def identities():
    # A period rotates three fields, adding offsets 4, 6 and -3.
    # Three periods therefore add seven to each, and 27 to the last field.
    shift = ((1, 0, 0, 0, 2), (0, 1, 0, 0, -3), (0, 0, 1, 0, 5), (0, 0, 0, 1, 11))
    rotate = ((0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (1, 0, 0, 0, 0), (0, 0, 0, 1, 0))
    finish = ((1, 0, 0, 0, 7), (0, 1, 0, 0, 1), (0, 0, 1, 0, -5), (0, 0, 0, 1, -2))
    n = 10**15
    laps = (n - 1) // 9
    check((1, 8, 9, 4), (shift, rotate, finish), n,
          (3 + 7 * laps, 5 + 7 * laps, 14 + 7 * laps, 15 + 27 * laps))

    # A downstream field depends on a two-cycle. Another path ends at a reset.
    step = ((0, 2, 0, 0, 0, 1), (0, 0, 1, 0, 0, 4), (0, 1, 0, 0, 0, -3),
            (0, 0, 0, 0, -2, 7), (0, 0, 0, 0, 0, 5))
    k = n // 2
    check((3, -7, 5, 12, 30), (step,), n, (n + 17, k - 7, k + 5, -3, 5))
    check((3, -7, 5, 12, 30), (step,), n - 1, (n - 15, k + 8, k - 11, -3, 5))

    # Successive discrete integrals yield binomial coefficients.
    cascade = ((1, 0, 0, 1), (1, 1, 0, 0), (0, 1, 1, 0))
    check((0, 0, 0), (cascade,), n, (n, comb(n, 2), comb(n, 3)))
    transient = ((0, 0, 0, 0), (1, 1, 0, 1), (0, 1, 1, 0))
    check((5, 0, 0), (transient,), n, (0, n + 5, comb(n, 2) + 5 * (n - 1)))

    # A three-cycle in two coupled fields coexists with a growing third field.
    cycle = ((0, 1, 0, 0), (-1, -1, 0, 0), (0, 0, 1, 2))
    check((3, 4, 8), (cycle,), n, (4, -7, 8 + 2 * n))

    # Alternating growth forces the general power calculation.
    alternating = ((-1, 1, 0), (0, -1, 0))
    check((5, 3), (alternating,), n, (5 - 3 * n, 3))
    check((5, 3), (alternating,), n - 1, (3 * (n - 1) - 5, -3))

    # Integer precision well beyond machine words, within the stated bit bound.
    check((1,), (((2, 1),),), 4094, ((1 << 4095) - 1,))


if __name__ == "__main__":
    random_jobs()
    structured()
    identities()
    print("Passed 560 random schedules, boundary checks and exact long-run identities.")
