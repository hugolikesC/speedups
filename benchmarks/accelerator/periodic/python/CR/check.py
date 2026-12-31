"""Independent checks for simultaneous updates, period boundaries and jumps."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _compose, _dot, advance


def simulate(state, schedule, ticks):
    for i in range(ticks):
        result = []
        for row in schedule[i % len(schedule)]:
            value = row[-1]
            for j, old in enumerate(state):
                value += old * row[j]
            result.append(value)
        state = tuple(result)
    return state


def verify(state, schedule, ticks, expected=None):
    if expected is None:
        assert ticks <= 512
        expected = simulate(state, schedule, ticks)
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def draw_step(rng, d, kind):
    permutation = list(range(d))
    rng.shuffle(permutation)
    rows = []
    for i in range(d):
        coefficients = [0] * d
        if kind == 0:
            coefficients = [rng.choice((-2, -1, 1, 2)) for _ in range(d)]
        elif kind == 1:
            for _ in range(rng.randint(1, 3)):
                coefficients[rng.randrange(d)] = rng.choice((-2, -1, 1, 2))
        elif kind == 2:
            coefficients[permutation[i]] = rng.choice((-1, 1))
        elif kind == 3:
            if i % 3:
                coefficients[i] = 1
                coefficients[i - 1] = -1
        elif kind == 4:
            coefficients[i] = 1
            if i:
                coefficients[rng.randrange(i)] = rng.choice((-1, 1))
        # Kind five overwrites all coordinates.
        rows.append(tuple(coefficients) + (rng.randrange(-9, 10),))
    return tuple(rows)


def random_cases():
    rng = Random(539187)
    for trial in range(448):
        d = 16 if trial % 37 == 0 else rng.randint(1, 8)
        length = 16 if trial % 41 == 0 else rng.randint(1, 6)
        state = tuple(rng.randint(-20, 20) for _ in range(d))
        kind = trial % 7
        schedule = tuple(
            draw_step(rng, d, kind if kind != 6 else rng.randrange(6))
            for _ in range(length)
        )
        partial = rng.randrange(length)
        ticks = (0, partial, length, 4 * length + partial,
                 5 * length + partial, 13 * length, 21 * length + partial,
                 29 * length + partial)[trial % 8]
        verify(state, schedule, ticks)


def products():
    # Check the portable dot product even on interpreters with math.sumprod.
    rng = Random(431)
    for d in range(1, 17):
        for kind in range(6):
            first = draw_step(rng, d, (kind + 1) % 6)
            second = draw_step(rng, d, kind)
            composed = _compose(second, first, _dot)
            # The origin and the basis determine an affine transformation.
            for j in range(d + 1):
                state = tuple(int(i == j) for i in range(d))
                assert simulate(state, (composed,), 1) == simulate(state, (first, second), 2)


def switching():
    # Repeated squaring fills a sparse cycle with successively more diagonals.
    d = 8
    cycle = tuple(
        tuple(int(j == i or j == (i + 1) % d) for j in range(d)) + (i - 3,)
        for i in range(d)
    )
    verify(tuple(range(d)), (cycle,), 153)

    # The dense linear part squares to four times the identity.
    dense = ((1, 1, 1, 1, -3), (1, -1, 1, -1, 0),
             (1, 1, -1, -1, 8), (1, -1, -1, 1, -1))
    verify((1, 2, 5, 9), (dense,), 97)

    # Trace alone must never certify polynomial growth.
    verify((2, -3), (((2, 1, 0), (1, 0, 1)),), 151)
    verify((1000000,), (((-1000000, 31),),), 181)
    verify((1, 2), (((0, 1, 1), (1, 0, -1)),), 0)


def long_cases():
    # Simultaneous prefix additions implement Pascal's identity.
    n = 10**15
    d = 8
    step = tuple(
        tuple(int(j == i or j == i - 1) for j in range(d)) + (int(i == 0),)
        for i in range(d)
    )
    verify((0,) * d, (step,), n, tuple(comb(n, j) for j in range(1, d + 1)))

    # Rotate and negate. Every 16 steps restore all linear coefficients.
    d = 16
    initial = tuple(i * i - 6 for i in range(d))
    offsets = tuple(3 * i - 14 for i in range(d))
    rotation = tuple(
        tuple(-int(j == (i + 1) % d) for j in range(d)) + (offsets[i],)
        for i in range(d)
    )
    cycles, tail = divmod(n - 3, d)
    expected = []
    for i in range(d):
        terms = [(-1)**j * offsets[(i + j) % d] for j in range(d)]
        start = (-1)**tail * initial[(i + tail) % d]
        expected.append(start + cycles * sum(terms) + sum(terms[:tail]))
    verify(initial, (rotation,), n - 3, tuple(expected))

    # A transfer clears y. Every complete pair adds five to x and sets y=2x+1.
    first = ((1, 0, 0, 5), (0, 0, 0, 0), (0, 1, 1, 0))
    second = ((1, 0, 0, 0), (2, 0, 0, 1), (0, 0, 1, -3))
    x, y, z = 7, -4, 2
    pairs = (n - 1) // 2
    final = (x + 5 * (pairs + 1), 0,
             z + y + (2 * x + 1) * pairs + 5 * pairs * (pairs + 1) - 3 * pairs)
    verify((x, y, z), (first, second), n - 1, final)

    # The first two fields cycle every three steps. The third keeps growing.
    mixed = ((0, -1, 0, 0), (1, -1, 0, 0), (0, 0, 1, 3))
    xy = ((3, -5), (5, 8), (-8, -3))[(n - 2) % 3]
    verify((3, -5, 7), (mixed,), n - 2, xy + (7 + 3 * (n - 2),))
    # After one reset the changes alternate. Finish on the swap, midway
    # through a period, with an odd number of complete periods.
    swap = ((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, -7))
    add = ((1, 0, 0, 2), (0, 1, 0, 3), (0, 0, 1, 0))
    drift = 5 * ((n - 1) // 4)
    verify((4, -3, 9), (swap, add), n - 1, (7 + drift, -1 + drift, -7))

    # Four stored fields plus their omitted negative sum form a five-cycle.
    # None of the first four increments repeat, so this exercises powering.
    ring = (1, -2, 3, 4, -6)
    rotate = (
        (0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (0, 0, 0, 1, 0, 0),
        (-1, -1, -1, -1, 0, 0), (0, 0, 0, 0, 1, 2),
    )
    turns = n - 7
    target = tuple(ring[(i + turns) % 5] for i in range(4))
    verify(ring[:4] + (13,), (rotate,), turns, target + (13 + 2 * turns,))
    verify((11,), (((-1, 9),), ((-1, 14),)), n, (11 + 5 * (n // 2),))


if __name__ == "__main__":
    random_cases()
    products()
    switching()
    long_cases()
