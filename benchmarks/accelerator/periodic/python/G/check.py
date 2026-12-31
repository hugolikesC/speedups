"""Independent tick simulator plus closed forms at large horizons."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def direct(state, schedule, ticks):
    for t in range(ticks):
        next_state = []
        for row in schedule[t % len(schedule)]:
            total = row[-1]
            for j in range(len(state)):
                total += row[j] * state[j]
            next_state.append(total)
        state = tuple(next_state)
    return state


def verify(state, schedule, ticks, expected=None):
    d = len(state)
    assert 1 <= d <= 16 and 1 <= len(schedule) <= 16
    assert 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    if expected is None:
        assert ticks <= 640
        expected = direct(state, schedule, ticks)
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def random_case(seed):
    rng = Random(seed)
    d = rng.randint(9, 16) if seed % 17 == 0 else rng.randint(1, 8)
    period = rng.randint(6, 16) if seed % 19 == 0 else rng.randint(1, 5)
    state = tuple(rng.randint(-10, 10) for _ in range(d))
    reset = rng.randrange(period)
    schedule = []
    for index in range(period):
        mode = rng.randrange(5) if seed % 6 == 5 else seed % 6
        order = list(range(d))
        rng.shuffle(order)
        rows = []
        for i in range(d):
            if mode == 0:
                coefficients = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
            elif mode == 1:
                coefficients = [rng.choice((0, 0, 0, 0, -2, 1, 2)) for _ in range(d)]
            elif mode == 2:
                coefficients = [int(j == order[i]) for j in range(d)]
            elif mode == 3:
                coefficients = ([0] * d if index == reset else
                                [rng.randint(-1, 1) for _ in range(d)])
            else:
                coefficients = [rng.randint(-1, 1) for _ in range(i)] + [1] + [0]*(d-i-1)
            rows.append(tuple(coefficients) + (rng.randint(-8, 8),))
        schedule.append(tuple(rows))
    return state, tuple(schedule)


def boundaries():
    first = ((0, 1, 2), (1, 0, -4))
    second = ((1, 1, -1), (-1, 0, 3))
    x = (2, -3)
    verify(x, (first, second), 0, x)
    verify(x, (first, second), 1, (-1, -2))
    verify(x, (first, second), 2, (-4, 4))
    verify(x, (first, second), 3, (6, -8))
    for t in (4, 6, 7, 8, 10, 11, 12, 27, 38, 99):
        verify(x, (first, second), t)
        verify(x, (second, first), t)
    verify((1,), (((2, 0),),), 4095, (1 << 4095,))
    verify((5,), (((-2, 3),),), 47)
    verify((-7,), (((-1, 9),),), 10**15 - 1, (16,))
    verify((9,), (((0, 6),), ((-2, 1),)), 10**15, (-11,))
    verify((-12,), (((1, 1_000_000),),), 10**15, (10**21 - 12,))


def large_cases():
    n = 10**15
    # Simultaneous sums of the preceding coordinate yield binomial coefficients.
    step = tuple(tuple(int(j == i or j == i - 1) for j in range(6)) + (int(i == 0),)
                 for i in range(6))
    verify((0,) * 6, (step,), n, tuple(comb(n, k) for k in range(1, 7)))

    # After the first reset the middle field gains six each tick.
    reset = ((0, 0, 0, 7), (1, 1, 0, -1), (0, 1, 1, 0))
    verify((-3, 5, 2), (reset,), n,
           (7, 1 + 6*(n-1), 7 + (n-1) + 6*comb(n-1, 2)))

    # Two noncommuting steps make one period (x-2, y+3x+5).
    first = ((1, 0, 1), (2, 1, 0))
    second = ((1, 0, -3), (1, 1, 4))
    q = (n - 1) // 2
    x, y = 4 - 2*q, -2 + 17*q - 3*q*(q-1)
    verify((4, -2), (first, second), n - 1, (x + 1, y + 2*x))

    # The fourth coordinate has a transient. Changes then have period two.
    swap = ((0, 1, 0, 0, 1), (1, 0, 0, 0, 3),
            (0, 0, 1, 0, 2), (0, 0, 0, 0, 4))
    q = (n - 7) // 2
    verify((5, -1, 8, 15), (swap,), n - 7, (4*q, 8 + 4*q, 8 + 2*(n-7), 4))

    # Around (4,-2), the linear part L satisfies L cubed = -I.
    # n is four past a multiple of six, so L**n = -L.
    rotation = ((2, -3, -10), (1, -1, -8))
    verify((7, -5), (rotation,), n, (-11, -8))
    # Split the same rotation into two steps. Leave one shift as a tail.
    shift = ((1, 0, 1), (0, 1, -2))
    after_shift = ((2, -3, -18), (1, -1, -11))
    verify((7, -5), (shift, after_shift), n - 1, (20, 2))

    # The three rings return to their joint phase only after 140 steps.
    state = tuple(range(16))
    rows, expected = [], []
    ticks = n - 19
    for base, width, drift in ((0, 5, -3), (5, 4, 2), (9, 7, 1)):
        for i in range(width):
            source = base + (i - 1) % width
            rows.append(tuple(int(j == source) for j in range(16)) + (drift,))
            expected.append(state[base + (i - ticks) % width] + drift*ticks)
    verify(state, (tuple(rows),), ticks, tuple(expected))


def dense_schedule():
    # D(x) adds the dot product w.x to every field. D is its own inverse
    # since sum(w) is -2. Each step is D after a rotation and drift after D.
    w = (2, -2) * 7 + (2, -4)
    rings = ((0, 5), (5, 4), (9, 7))
    state = tuple(range(-8, 8))

    def transform(vector):
        delta = sum(a*b for a, b in zip(vector, w))
        return tuple(x + delta for x in vector)

    def rotate(vector, distance):
        return tuple(vector[base + (j - distance) % width]
                     for base, width in rings for j in range(width))

    steps = []
    for i in range(1, 17):
        distance = 1 if i < 16 else 2
        sources = rotate(tuple(range(16)), distance)
        correction = tuple(y - x for x, y in zip(w, rotate(w, -distance)))
        steps.append(tuple(tuple(int(j == src) + correction[j] for j in range(16)) + (-i,)
                           for src in sources))
    schedule = tuple(steps)
    for ticks in (53, 10**15 - 1):
        q, tail = divmod(ticks, 16)
        # Neighboring copies of D cancel. Each period moves 17 positions.
        drift = 136*q + tail*(tail + 1)//2
        moved = rotate(transform(state), 17*q + tail)
        expected = transform(tuple(x + drift for x in moved))
        if ticks == 53:
            assert expected == direct(state, schedule, ticks)
        verify(state, schedule, ticks, expected)


def main():
    boundaries()
    for seed in range(512):
        state, schedule = random_case(seed)
        d, period = len(state), len(schedule)
        short = (0, 1, period - 1, period, period + 1, 3*period, 4*period + 1)
        verify(state, schedule, short[seed % len(short)])
        verify(state, schedule, (2*d + 4)*period + seed % period)
    large_cases()
    dense_schedule()
    print("Passed 512 random schedules at two horizons each, boundaries and analytical jobs.")


if __name__ == "__main__":
    main()
