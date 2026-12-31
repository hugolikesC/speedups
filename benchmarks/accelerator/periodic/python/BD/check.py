"""Independent simultaneous updates, repeated motifs and long closed forms."""

from itertools import product
from math import comb
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import advance


def direct(state, schedule, ticks):
    assert ticks <= 256
    for t in range(ticks):
        previous = state
        state = tuple(row[-1] + sum(row[i] * previous[i] for i in range(len(previous)))
                      for row in schedule[t % len(schedule)])
    return state


def check(state, schedule, ticks, expected=None):
    d = len(state)
    assert type(state) is tuple and 1 <= d <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    if expected is None:
        expected = direct(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and len(actual) == d
    assert all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def scalar_cases():
    for multiplier in (0, 1, -1, -3, 5):
        first = ((multiplier, -7),)
        for schedule in ((first,), (first, ((-1, 9),), ((1, -3),))):
            for ticks in (0, 1, 2, 5, 6, 7, 8, 11, 33, 104):
                check((-11,), schedule, ticks)
    check((1_000_000,), (((-1_000_000, 1_000_000),),), 128)


def repeated_cases():
    a = ((1, 1, 2), (0, 1, 1))
    b = ((0, 1, -3), (1, 0, 2))
    c = ((1, 0, 0), (0, 1, -2))
    e = ((1, 0, 0), (0, 1, -1))
    reset = ((0, 0, 5), (0, 0, -2))
    state = (4, -7)
    check(state, (a, b), 2, (-9, 1))
    check(state, (b, a), 2, (-2, 7))
    # New tuple objects with the same values still represent one step.
    copy = tuple(tuple(value for value in row) for row in a)
    patterns = (
        (a, b, c, copy, b, e, a, b, c, e),
        (a,) * 8 + (c,) + (copy,) * 6 + (b,),
        (a, b, c) * 5,
        (a, b, c) * 4 + (a, b),
        (a, c, e, c, a, e, c, e, c, a, c, e),
        (a, b, reset, b, c, c, reset, a),
        (reset, a, b) * 3,
    )
    for schedule in patterns:
        for q in (0, 1, 2, 5, 12):
            for tail in range(len(schedule)):
                check(state, schedule, q * len(schedule) + tail)
    # All two-symbol schedules through length six, including overlapping
    # pairs and near-periods with a different last step.
    for size in range(1, 7):
        for schedule in product((a, b), repeat=size):
            for tail in range(size):
                check(state, schedule, 11 * size + tail)


def random_case(seed):
    rng = Random(60133 + seed)
    d = rng.randint(1, 16) if seed % 9 == 0 else rng.randint(1, 6)
    period = rng.randint(1, 16)
    state = tuple(rng.randint(-20, 20) for _ in range(d))

    def step(kind):
        order = list(range(d))
        rng.shuffle(order)
        result = []
        for i in range(d):
            if kind == 0:
                row = [rng.choice((-3, -1, 1, 2)) for _ in range(d)]
            elif kind == 1:
                row = [rng.choice((0, 0, 0, -1, 1)) for _ in range(d)]
            elif kind == 2:
                row = [0] * d
            elif kind == 3:
                row = [0] * d
                row[order[i]] = rng.choice((-1, 1))
            else:
                row = [0] * d
                row[i] = 1
                if i:
                    row[i - 1] = rng.choice((-2, 0, 1))
            result.append(tuple(row) + (rng.randint(-8, 8),))
        return tuple(result)

    style = seed % 8
    if style in (0, 1, 3, 4):
        sequence = [step(style) for _ in range(period)]
    elif style == 2:
        sequence = [step(1) for _ in range(period)]
        sequence[rng.randrange(period)] = step(2)
    elif style == 5:
        choices = [step(0), step(1), step(3)]
        sequence = [rng.choice(choices) for _ in range(period)]
    elif style == 6:
        block = [step(rng.choice((0, 1, 3, 4))) for _ in range(rng.randint(1, 4))]
        sequence = block * rng.randint(1, 16 // len(block))
    else:
        sequence = [step(rng.choice((0, 1, 3, 4))) for _ in range(period)]
    schedule = tuple(sequence)
    if seed % 23 == 0:
        ticks = 0
    elif seed % 13 == 0:
        ticks = rng.randrange(len(schedule))
    else:
        ticks = rng.randint(1, 110)
    check(state, schedule, ticks)


def large_cases():
    limit = 10**15
    # Simultaneous prefix counters give binomial coefficients.
    counters = ((1, 0, 0, 1), (1, 1, 0, 0), (0, 1, 1, 0))
    check((0, 0, 0), (counters,) * 16, limit, (limit, comb(limit, 2), comb(limit, 3)))

    # Two shift-swap pairs translate by (1, 1). A final shift in each
    # period gives (4, -1). Three tail steps swap the values and add one.
    shift = ((1, 0, 3), (0, 1, -2))
    swap = ((0, 1, 0), (1, 0, 0))
    ticks = limit - 2
    q = ticks // 5
    check((9, -11), (shift, swap, shift, swap, shift), ticks, (-10 - q, 10 + 4 * q))

    # A partial period may finish before the most recent reset position.
    reset = ((0, 0, 7), (0, 0, -5))
    check((100, 200), (swap, shift, reset, shift, swap), limit - 4, (10, -7))
    alternating = ((0, 1, 2), (1, 0, 3))
    q = (limit - 1) // 2
    check((4, -7), (alternating,), limit - 1, (-5 + 5 * q, 7 + 5 * q))
    check((19,), (((-1, 4),),), limit - 1, (-15,))

    # Rotate three disjoint rings about fixed offsets. Their joint period
    # is 105, longer than the dimension and the short difference probe.
    ticks = limit - 17
    d = 15
    origin = tuple(3 * i - 20 for i in range(d))
    state = tuple(i * i + origin[i] for i in range(d))
    rows, expected = [], []
    start = 0
    for length in (3, 5, 7):
        for index in range(length):
            i = start + index
            j = start + (index + 1) % length
            rows.append(tuple(int(k == j) for k in range(d)) + (origin[i] - origin[j],))
            final = start + (index + ticks) % length
            expected.append(origin[i] + final**2)
        start += length
    check(state, (tuple(rows),), ticks, tuple(expected))

    # One transient step followed by quadratic growth.
    transient = ((0, 0, 0, 3), (1, 1, 0, 0), (0, 1, 1, 0))
    check((8, -2, 9), (transient,), limit,
          (3, 3 * limit + 3, 7 + 3 * comb(limit, 2) + 3 * (limit - 1)))

    # The top binomial coefficient needs the final difference probe.
    ladder = tuple(tuple(int(j == i or j == i - 1) for j in range(16))
                   + (int(i == 0),) for i in range(16))
    check((0,) * 16, (ladder,), ticks, tuple(comb(ticks, k) for k in range(1, 17)))

    # A dense affine map in coordinates x = y + u * sum(y), with sum(u)
    # zero. In the y coordinates it rotates two rings and adds one to
    # every component. The first differences have period 15, exceeding 9.
    u = (2, -3, 1, 4, -2, -4, 5, -3)
    assert sum(u) == 0
    y = tuple(i * i for i in range(1, 9))
    state = tuple(v + offset * sum(y) for v, offset in zip(y, u))
    dense, expected = [], []
    for start, length in ((0, 3), (3, 5)):
        for index in range(length):
            i = start + index
            source = start + (index + 1) % length
            dense.append(tuple(u[i] - u[source] + int(j == source) for j in range(8))
                         + (1 + 8 * u[i],))
            final = start + (index + ticks) % length
            expected.append(y[final] + ticks + u[i] * (sum(y) + 8 * ticks))
    check(state, (tuple(dense),), ticks, tuple(expected))


if __name__ == "__main__":
    scalar_cases()
    repeated_cases()
    for seed in range(768):
        random_case(seed)
    large_cases()
    print("Scalar cases, repeated motifs, 768 random schedules and nine large jobs passed")
