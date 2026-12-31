"""Independent simulation and exact large cases for repeated affine steps."""

import random
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def direct(state, schedule, ticks):
    d = len(state)
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        next_state = []
        for row in step:
            total = row[d]
            for j in range(d):
                total += row[j] * state[j]
            next_state.append(total)
        state = tuple(next_state)
    return state


def check(state, schedule, ticks, expected=None):
    if expected is None:
        expected = direct(state, schedule, ticks)
    answer = advance(state, schedule, ticks)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (state, schedule, ticks, expected, answer)


def random_step(rng, d, style):
    permutation = list(range(d))
    rng.shuffle(permutation)
    rows = []
    for i in range(d):
        if style == 0:
            values = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
        elif style == 1:
            values = [rng.choice((-1, 1)) if rng.randrange(5) == 0 else 0
                      for _ in range(d)]
        elif style == 2:
            values = [0] * d
        elif style == 3:
            values = [0] * d
            values[permutation[i]] = rng.choice((-1, 1))
        elif style == 4:
            values = [0] * d
            values[i] = 1
            if i:
                values[i - 1] = rng.choice((-2, -1, 1, 2))
        else:
            values = [rng.randint(-1, 1) for _ in range(d)]
            if rng.randrange(3) == 0:
                values = [0] * d
        rows.append(tuple(values) + (rng.randint(-20, 20),))
    return tuple(rows)


def small_checks():
    rng = random.Random(300924)
    for trial in range(480):
        d = rng.randint(1, 8)
        p = rng.randint(1, 5)
        state = tuple(rng.randint(-20, 20) for _ in range(d))
        style = trial % 7
        schedule = tuple(random_step(rng, d, style if style < 6 else rng.randrange(6))
                         for _ in range(p))
        # Even the dense jobs have at most 75 small-coefficient steps.
        ticks = rng.randint(0, 75)
        check(state, schedule, ticks)
        if trial < 42:
            for ticks in (0, 1, p - 1, p, p + 1, 3 * p, 3 * p + 1, 4 * p):
                check(state, schedule, ticks)

    # Maximum period and dimension with a partial final period.
    state = tuple(i - 7 for i in range(16))
    for style in (1, 2, 3, 4):
        schedule = tuple(random_step(rng, 16, style) for _ in range(16))
        check(state, schedule, 87)
    for a in (-3, -1, 0, 1, 2):
        for ticks in (0, 1, 6, 21, 127):
            check((-8,), (((a, 7),),), ticks)
    for i in range(81):
        # Every two-dimensional linear part over coefficients -1, 0 and 1.
        a, b, c, d = (i // (3**j) % 3 - 1 for j in range(4))
        check((3, -4), (((a, b, 2), (c, d, -1)),), 42)
    # No cycle is required to commute with its unfinished prefix.
    changing = (((0, 1, 2), (1, 0, -1)), ((1, 0, 3), (0, 1, 4)))
    for ticks in range(17):
        check((4, -3), changing, ticks)


def large_checks():
    horizon = 10**15

    # The two reflections add three per full period.
    reflections = (((-1, 4),), ((-1, 7),))
    q = (horizon - 1) // 2
    check((11,), reflections, horizon - 1, (4 - (11 + 3 * q),))

    # F(x,y) = (y+5,x+3), so two cycles add eight to each entry.
    changing = (((0, 1, 2), (1, 0, -1)), ((1, 0, 3), (0, 1, 4)))
    pairs = (horizon - 1) // 4
    # The final three steps are one full cycle followed by the swap.
    check((4, -3), changing, horizon - 1, (9 + 8 * pairs, 1 + 8 * pairs))

    # Only the second field integrates the first. The last resets at once.
    ramp = (((1, 0, 0, 3), (1, 1, 0, 0), (0, 0, 0, -5)),)
    n = horizon - 31
    check((-2, 7, 2), ramp, n, (3 * n - 2, 7 - 2 * n + 3 * comb(n, 2), -5))

    # Pascal's identity gives every coordinate, including degree sixteen.
    d = 16
    cascade = tuple(tuple(int(j == i or j + 1 == i) for j in range(d))
                    + (int(i == 0),) for i in range(d))
    check((0,) * d, (cascade,), horizon, tuple(comb(horizon, k) for k in range(1, d + 1)))

    # Three independent rotations have a joint period longer than d.
    state = tuple(10 * j - 47 for j in range(d))
    rows = []
    expected = []
    n = horizon - 7
    for base, length in ((0, 3), (3, 5), (8, 8)):
        turns, remainder = divmod(n, length)
        charges = tuple(2 * i - 3 for i in range(length))
        for i in range(length):
            source = base + (i + 1) % length
            rows.append(tuple(int(j == source) for j in range(d)) + (charges[i],))
            tail = sum(charges[(i + j) % length] for j in range(remainder))
            expected.append(state[base + (i + remainder) % length]
                            + turns * sum(charges) + tail)
    check(state, (tuple(rows),), n, tuple(expected))

    # A dense change of coordinates hides a sign-alternating Pascal
    # recurrence. Adding alternating signs times the coordinate sum keeps
    # that sum unchanged, so subtracting the same amounts inverts the map.
    signs = tuple(1 if i % 2 == 0 else -1 for i in range(d))
    mix = tuple(tuple(int(i == j) + signs[i] for j in range(d)) + (0,)
                for i in range(d))
    unmix = tuple(tuple(int(i == j) - signs[i] for j in range(d)) + (0,)
                  for i in range(d))
    negative = tuple(tuple(-int(i == j or i == j + 1) for j in range(d)) + (0,)
                     for i in range(d))
    state = tuple(int(i == 0) - signs[i] for i in range(d))
    cycles = (horizon - 1) // 3
    coordinates = tuple((-1 if cycles % 2 else 1) * comb(cycles, i)
                        for i in range(d))
    total = sum(coordinates)
    expected = tuple(x - s * total for x, s in zip(coordinates, signs))
    check(state, (mix, negative, unmix), cycles * 3, expected)


if __name__ == "__main__":
    small_checks()
    large_checks()
    print("Passed 480 random schedules, 81 small maps, boundary cases and six large results.")
