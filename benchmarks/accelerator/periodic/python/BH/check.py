"""Independent simultaneous simulation and exact long-horizon checks."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        step = schedule[position]
        output = []
        for row in step:
            value = row[-1]
            for i in range(len(state)):
                value += state[i] * row[i]
            output.append(value)
        state = tuple(output)
        position += 1
        if position == len(schedule):
            position = 0
    return state


def verify(state, schedule, ticks, expected=None):
    assert 1 <= len(state) <= 16 and 1 <= len(schedule) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert len(step) == len(state)
        for row in step:
            assert len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert 0 <= ticks <= 10**15
    if expected is None:
        assert ticks <= 350
        expected = simulate(state, schedule, ticks)
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def random_step(rng, n, mode):
    permutation = list(range(n))
    rng.shuffle(permutation)
    step = []
    for i in range(n):
        if mode == 0:
            coeffs = [rng.choice((-3, -2, -1, 1, 2, 3)) for _ in range(n)]
        elif mode == 1:
            coeffs = [rng.choice((0, 0, 0, 0, 1, -1, 3)) for _ in range(n)]
        elif mode == 2:
            coeffs = [0] * n
        elif mode == 3:
            coeffs = [0] * n
            coeffs[permutation[i]] = rng.choice((-1, 1))
        elif mode == 4:
            coeffs = [rng.randint(-2, 2) if j < i else int(i == j) for j in range(n)]
        else:
            coeffs = [rng.choice((-1, 0, 1)) for _ in range(n)] if i else [0] * n
        step.append(tuple(coeffs) + (rng.randint(-9, 9),))
    return tuple(step)


def random_checks():
    rng = Random(722504)
    for i in range(540):
        n = rng.randint(1, 6)
        length = rng.randint(1, 5)
        state = tuple(rng.randint(-30, 30) for _ in range(n))
        style = i % 6
        schedule = tuple(random_step(rng, n, style if style != 5 else rng.randrange(6))
                         for _ in range(length))
        if style == 2 and length > 1:
            # Place one full reset between ordinary updates.
            reset = rng.randrange(length)
            schedule = tuple(step if j == reset else random_step(rng, n, j % 2)
                             for j, step in enumerate(schedule))
        choices = (0, 1, length - 1, length, length + 1, 2 * length, 3 * length,
                   5 * length, 11 * length, 12 * length, 13 * length + length - 1)
        ticks = rng.choice(choices) if i % 5 < 2 else rng.randrange(6 * length, 42 * length)
        verify(state, schedule, ticks)


def boundaries():
    rotate = ((0, -1, 3), (1, -1, 1))
    mixed = (((1, 2, 5), (-1, 1, -1)), rotate, ((0, 1, -2), (1, 0, 4)))
    for periods in (0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 15, 16, 17, 31, 32, 33, 63, 64, 65):
        for tail in range(3):
            verify((4, -7), mixed, periods * 3 + tail)
    for a in (-3, -1, 0, 1, 2):
        for ticks in (0, 1, 2, 3, 9, 44):
            verify((-9,), (((a, -7),),), ticks)
    bound = 1_000_000
    verify((bound, -bound), (((bound, -bound, 3), (-bound, 0, -bound)),), 23)
    verify((8, -4), (((2, -1, 0), (2, -1, 0)), ((1, -1, 4), (1, -1, 5))), 95)
    period = tuple(((1, i, i - 3), (0, 1, -2)) for i in range(16))
    verify((3, 7), period, 16 * 14 + 15)


def large_checks():
    horizon = 10**15
    # Every counter receives its predecessor's old value. Pascal's identity
    # gives the complete 16-counter state, including the first counter.
    counters = tuple(tuple(int(i == j or i == j + 1) for j in range(16)) + (int(i == 0),)
                     for i in range(16))
    verify((0,) * 16, (counters,), horizon, tuple(comb(horizon, i) for i in range(1, 17)))

    # A full schedule maps (x, y, z) to (y, z - 1, x + 3).
    # Three schedules add two everywhere. Two schedules and two steps
    # add (2, 3, 2), keeping the order of the original coordinates.
    shifts = (
        ((1, 0, 0, 3), (0, 1, 0, 0), (0, 0, 1, 0)),
        ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
        ((1, 0, 0, 0), (0, 1, 0, -1), (0, 0, 1, 0)),
    )
    groups = 10**14
    verify((5, -2, 11), shifts, 9 * groups + 8,
           (2 * groups + 7, 2 * groups + 1, 2 * groups + 13))

    # Rotating coordinates then updating gives one Pascal step per period.
    # An extra rotation follows the final whole period.
    # shifts[1] sends (x, y, z) to (y, z, x), so undo that rotation as
    # part of the second step before adding old adjacent counters.
    cubic = (shifts[1], ((0, 0, 1, 1), (1, 0, 1, 0), (1, 1, 0, 0)))
    periods = horizon // 2 - 1
    verify((0, 0, 0), cubic, 2 * periods + 1, (comb(periods, 2), comb(periods, 3), periods))

    # Every two ticks add 2*y + z + 4 to x and four to y, restoring z.
    # The alternating sign prevents all higher differences from vanishing.
    shear = ((1, 1, 0, 1), (0, 1, 1, 2), (0, 0, -1, 0))
    k = groups + 11
    x, y, z = 3, -5, 7
    at_pair = x + k * (2 * y + z + 4) + 4 * k * (k - 1)
    verify((x, y, z), (shear,), 2 * k + 1,
           (at_pair + y + 4 * k + 1, y + 4 * k + z + 2, -z))

    # The affine rotation has order three. The horizon leaves one step.
    verify((11, -2), (((0, -1, 3), (1, -1, 1)),), horizon, (5, 14))
    # Information is fully shifted out after three steps.
    reset = ((0, 1, 0, 0), (0, 0, 1, 4), (0, 0, 0, 11))
    verify((7, 6, -1), (reset,), horizon - 1, (15, 15, 11))
    # The scalar period subtracts 14. The two-step tail sends x to 13 - x.
    verify((5,), (((-1, 6),), ((1, 7),), ((-1, -1),)), 3 * groups + 2, (8 + 14 * groups,))
    verify((-2,), (((-1, 7),),), horizon - 1, (9,))


if __name__ == "__main__":
    random_checks()
    boundaries()
    large_checks()
    print("Passed 540 random schedules, boundary checks and eight analytical long runs")
