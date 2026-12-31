"""Independent step simulation and closed forms for long schedules."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        following = []
        for row in schedule[phase]:
            value = row[len(state)]
            for j in range(len(state)):
                value += state[j] * row[j]
            following.append(value)
        state = tuple(following)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def verify(state, schedule, ticks, expected=None):
    assert 1 <= len(state) <= 16 and 1 <= len(schedule) <= 16
    assert 0 <= ticks <= 10**15
    assert all(len(step) == len(state) for step in schedule)
    assert all(len(row) == len(state) + 1 for step in schedule for row in step)
    if expected is None:
        assert ticks <= 320
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def make_step(rng, n, kind):
    order = list(range(n))
    rng.shuffle(order)
    step = []
    for i in range(n):
        offset = rng.randint(-9, 9)
        if kind == "dense":
            row = [rng.choice((-2, -1, 1, 2)) for _ in range(n)]
        else:
            row = [0] * n
            if kind == "permutation":
                row[order[i]] = 1
                offset = 0
            elif kind == "signed":
                row[order[i]] = rng.choice((-1, 1))
            elif kind == "sparse":
                for _ in range(rng.randint(0, 3)):
                    row[rng.randrange(n)] = rng.choice((-3, -1, 1, 2))
            elif kind == "counter":
                row[i] = 1
                if i:
                    row[i - 1] = rng.randint(-2, 2)
            else:
                assert kind == "reset"
        step.append(tuple(row) + (offset,))
    return tuple(step)


def random_cases():
    rng = Random(297013)
    kinds = ("dense", "permutation", "signed", "sparse", "counter", "reset")
    for trial in range(512):
        n = rng.randint(1, 16 if trial < 64 else 8)
        period = rng.randint(1, 16 if trial < 64 else 6)
        state = tuple(rng.randint(-50, 50) for _ in range(n))
        kind = kinds[trial % len(kinds)]
        schedule = tuple(make_step(rng, n, kind if trial % 7 else rng.choice(kinds))
                         for _ in range(period))
        ticks = rng.randint(1, 80)
        verify(state, schedule, ticks)
        if trial < 64:
            verify(state, schedule, 0)
            verify(state, schedule, period - 1)
            verify(state, schedule, period * 2)
            verify(state, schedule, period * (n + 3) + 1)


def long_cases():
    # Each completed pair adds two to x, x - 1 to y, and y + x to z.
    a = ((1, 0, 0, 2), (1, 1, 0, 0), (0, 0, 1, 0))
    b = ((1, 0, 0, 0), (0, 1, 0, -1), (0, 1, 1, 0))
    ticks = 10**15 - 1
    k = ticks // 2
    x = 2 + 2 * k
    y = -3 + k + 2 * comb(k, 2)
    z = 5 - k + 3 * comb(k, 2) + 2 * comb(k, 3)
    verify((2, -3, 5), (a, b), ticks, (x + 2, y + x, z))

    # Each rotation of three positions adds five to every entry.
    rotate = ((0, 1, 0, 1), (0, 0, 1, -2), (1, 0, 0, 6))
    ticks = 10**15
    rounds = ticks // 3
    verify((3, -7, 10), (rotate,), ticks, tuple(v + 5 * rounds for v in (-6, 8, 9)))

    # The last field moves inside a period but returns after both steps.
    # x has zero change on the fifth pair and still depends on the moving y.
    first = ((1, 1, 0, 0, 0), (0, 1, 0, 0, 0),
             (0, 0, 1, 1, 0), (0, 0, 0, 1, 2))
    second = ((-1, 0, 0, 1, -2), (0, -1, 0, 0, 0),
              (0, 0, 1, 0, 0), (0, 0, 0, 1, -2))
    for ticks in (10**15, 10**15 - 5):
        k, tail = divmod(ticks, 2)
        sign = -1 if k & 1 else 1
        x = sign * (k - 1) + (k & 1) * 7
        y = sign
        z = 8 + 7 * k
        result = (x + y, y, z + 7, 9) if tail else (x, y, z, 7)
        verify((-1, 1, 8, 7), (first, second), ticks, result)

    # After recentering, each step negates the state and adds a shear.
    # The shear squared vanishes because the direction sums to zero.
    direction = (1, 2, -1, -2)
    pivot = (3, 1, -2, 4)
    state = (4, -6, 2, 3)
    step = tuple(tuple(-int(i == j) - u for j in range(4))
                 + (2 * pivot[i] + u * sum(pivot),) for i, u in enumerate(direction))
    for ticks in (10**15 - 3, 10**15):
        sign = -1 if ticks & 1 else 1
        diff = sum(state) - sum(pivot)
        answer = tuple(p + sign * (s - p + ticks * u * diff)
                       for s, p, u in zip(state, pivot, direction))
        verify(state, (step,), ticks, answer)

    # Three separate rings whose combined period exceeds the field count.
    ticks = 10**15
    state = tuple(i * i - 30 for i in range(15))
    step = []
    answer = []
    base = 0
    for size in (3, 5, 7):
        for i in range(size):
            source = base + (i + 1) % size
            step.append(tuple(int(j == source) for j in range(15)) + (0,))
            answer.append(state[base + (i + ticks) % size])
        base += size
    verify(state, (tuple(step),), ticks, tuple(answer))

    verify((7,), (((2, 1),),), 2048, (8 * 2**2048 - 1,))
    verify((4,), (((1, -7),), ((-1, 2),)), 10**15 - 1, (-2,))


def boundaries():
    # Every field integrates the previous one, with a unit input to field zero.
    # This needs the full order of the finite difference check.
    ticks = 10**15
    cascade = tuple(tuple(int(i == j or i == j + 1) for j in range(16))
                    + (int(i == 0),) for i in range(16))
    verify((0,) * 16, (cascade,), ticks, tuple(comb(ticks, i + 1) for i in range(16)))

    # A two-period transient before steady increments.
    shift = ((0, 0, 0, 5), (1, 0, 0, 0), (0, 1, 1, 0))
    verify((3, -4, 7), (shift,), ticks, (5, 5, 6 + 5 * (ticks - 2)))

    # Both extreme signs, the maximum schedule length and an incomplete cycle.
    limit = 1_000_000
    initial = tuple((-1)**i * limit for i in range(16))
    schedule = []
    for phase in range(16):
        if phase % 2:
            step = tuple(tuple(initial[i] if j == 15 - i else 0 for j in range(16))
                         + (initial[15 - i],) for i in range(16))
        else:
            step = tuple((0,) * 16 + (initial[(i + phase) % 16],) for i in range(16))
        schedule.append(step)
    for count in (0, 1, 15, 16, 17, 31, 32, 33, 77):
        verify(initial, tuple(schedule), count)


if __name__ == "__main__":
    random_cases()
    long_cases()
    boundaries()
    print("Passed 512 random schedules, short boundary checks and eleven analytical jobs.")
