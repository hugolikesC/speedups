"""Differential and analytical checks for one-shot schedule jumps."""

from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from candidate import advance


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        updated = []
        for row in schedule[phase]:
            value = row[-1]
            for j, old in enumerate(state):
                value += row[j] * old
            updated.append(value)
        state = tuple(updated)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check(state, schedule, ticks, expected=None):
    d = len(state)
    assert type(state) is type(schedule) is tuple
    assert 1 <= d <= 16 and 1 <= len(schedule) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        assert all(type(row) is tuple and len(row) == d + 1 for row in step)
        assert all(type(x) is int and abs(x) <= 1_000_000 for row in step for x in row)
    assert 0 <= ticks <= 10**15
    if expected is None:
        assert ticks <= 256
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def random_jobs():
    rng = Random(301708)
    for trial in range(480):
        d = rng.randint(1, 8)
        count = rng.randint(1, 6)
        state = tuple(rng.randint(-30, 30) for _ in range(d))
        family = trial % 5
        reset = rng.randrange(count)
        order = list(range(d))
        rng.shuffle(order)
        direction = [rng.choice((-1, 1)) for _ in range(d)]
        schedule = []
        for phase in range(count):
            step = []
            sources = list(range(d))
            rng.shuffle(sources)
            weights = [rng.randint(-2, 2) for _ in range(d)]
            weights[-1] = -direction[-1] * sum(
                direction[j] * weights[j] for j in range(d - 1)
            )
            for i in range(d):
                coeff = [0] * d
                bias = rng.randint(-10, 10)
                if family == 0:
                    # Arbitrary dense updates between complete resets.
                    if phase != reset:
                        coeff = [rng.randint(-3, 3) for _ in range(d)]
                elif family == 1:
                    # Signed permutations with independent offsets.
                    coeff[sources[i]] = rng.choice((-1, 1))
                elif family == 2:
                    # Same triangular order every phase, hidden by a permutation.
                    coeff[i] = rng.choice((-1, 0, 1, 1))
                    for j in range(d):
                        if order[j] < order[i] and rng.randrange(2):
                            coeff[j] = rng.randint(-2, 2)
                elif family == 3:
                    # Copies, broadcasts, unchanged rows and resets.
                    if rng.randrange(3):
                        coeff[i] = 1
                        bias = 0
                    elif rng.randrange(3):
                        coeff[rng.randrange(d)] = rng.choice((-1, 1))
                else:
                    # Dense shears with a common direction. All weights
                    # annihilate that direction, so growth stays polynomial.
                    coeff = [direction[i] * w for w in weights]
                    coeff[i] += 1
                step.append(tuple(coeff) + (bias,))
            schedule.append(tuple(step))
        schedule = tuple(schedule)
        horizon = rng.choice((0, 1, count - 1, count * 2 + 1, count * 3,
                              count * 3 + 1, rng.randint(6, 26) * count + rng.randrange(count),
                              rng.randint(10, 130)))
        check(state, schedule, horizon)
        if trial < 50:
            check(state, schedule, 29 * count + 1)


def boundaries():
    step = ((0, 1, 3), (1, 0, -3))
    for t in range(16):
        check((-7, 11), (step, step), t)
    check((-7, 11), (step, step), 10**15 - 1, (14, -10))
    check((2, 5), (((0, 1, -3), (1, 0, 3)),), 10**15, (2, 5))
    check((1_000_000,), (((-1, -1_000_000),),), 10**15 - 1, (-2_000_000,))

    # Signed copies, resets and translations, including offsets that cancel.
    options = tuple(((k, b),) for k in (-1, 0, 1) for b in (-1, 0, 1))
    for first in options:
        for second in options:
            check((-9,), (first, second), 27)

    # Two initial transients precede polynomial growth. Include the first
    # horizons that extend past the finite difference samples.
    delayed = ((0, 0, 0, 0, 0, 2), (1, 0, 0, 0, 0, 0),
               (0, 1, 1, 0, 0, 0), (0, 0, 1, 1, 0, 0), (0, 0, 0, 1, 1, 0))
    for t in (4, 6, 7, 8, 9, 27, 121):
        check((13, -17, 2, 5, -11), (delayed,), t)

    # Maximal schedule with a very sparse set of changes.
    state = tuple(range(16))
    phases = []
    for i in range(16):
        rows = []
        for j in range(16):
            row = [0] * 17
            row[j] = 1
            if j == i:
                row[-1] = i - 6
            rows.append(tuple(row))
        phases.append(tuple(rows))
    for n in (0, 1, 15, 16, 31, 47, 48, 49, 159):
        check(state, tuple(phases), n)


def large_jobs():
    # A field changes during the period and is restored by its end.
    # A full pair adds 2x+3 to y and x+2 to z, then resets the last field.
    steps = (
        ((1, 0, 0, 0, 3), (1, 1, 0, 0, 0), (0, -1, 1, 0, 2), (0, 0, 0, 0, 4)),
        ((1, 0, 0, 0, -3), (1, 1, 0, 0, 0), (0, 1, 1, 0, 0), (1, 0, 0, 0, 0)),
    )
    t = 10**15 - 1
    x, y, z = 7, -5, 9
    yy, zz = y + (t // 2) * (2 * x + 3), z + (t // 2) * (x + 2)
    check((x, y, z, 2), steps, t, (x + 3, yy + x, zz - yy + 2, 4))

    # Pascal's recurrence with 16 simultaneous fields, including an
    # identity source whose initial value must reach the other positions.
    t = 10**15
    step = tuple(tuple(int(j == i or j == i - 1) for j in range(16)) + (0,)
                 for i in range(16))
    for t_short in (15, 16, 17, 18, 19, 31, 64):
        check((1,) + (0,) * 15, (step,), t_short)
    answer = [1]
    for k in range(1, 16):
        answer.append(answer[-1] * (t - k + 1) // k)
    check((1,) + (0,) * 15, (step,), t, tuple(answer))

    # Swapping two loads adds three to each. The third field reads the
    # previous first load. The last field resets only after the first tick.
    t = 10**15 - 2
    step = ((0, 1, 0, 0, 3), (1, 0, 0, 0, 3), (1, 0, 1, 0, 0), (0, 0, 0, 0, 7))
    check((4, -2, 9, 100), (step,), t,
          (4 + 3*t, -2 + 3*t, 9 + t + 3*t*(t - 1)//2, 7))

    # Two rotations return together only after 24 steps. One becomes
    # identity after three squarings. Each group has its own uniform offset.
    t = 10**15 - 17
    state = tuple(range(11))
    rows, result = [], []
    for start, width, bias in ((0, 8, 2), (8, 3, -3)):
        group = state[start:start + width]
        _, shift = divmod(t, width)
        result.extend(x + t*bias for x in group[shift:] + group[:shift])
        for j in range(width):
            row = [0] * 11
            row[start + (j + 1 if j + 1 < width else 0)] = 1
            rows.append(tuple(row) + (bias,))
    check(state, (tuple(rows),), t, tuple(result))

    # Around the fixed point (2,-3,7) the linear part is a negative
    # identity plus the lower shift. Its cube of the shift alone vanishes.
    t = 10**15 - 1
    step = ((-1, 0, 0, 4), (1, -1, 0, -8), (0, 1, -1, 17))
    a, b, c = 11, -4, 6
    check((a + 2, b - 3, c + 7), (step,), t,
          (2 - a, -3 - b + t*a, 7 - c + t*b - t*(t-1)//2*a))


if __name__ == "__main__":
    random_jobs()
    boundaries()
    large_jobs()
    print("Passed 480 random schedules, boundary cases and five analytical long runs.")
