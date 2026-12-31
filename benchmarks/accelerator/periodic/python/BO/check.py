"""Independent small simulations and exact long-horizon identities."""

from itertools import cycle, islice, product
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 128
    for step in islice(cycle(schedule), ticks):
        nxt = []
        for row in step:
            total = row[-1]
            for j, x in enumerate(state):
                total += row[j] * x
            nxt.append(total)
        state = tuple(nxt)
    return state


def verify(state, schedule, ticks, expected=None):
    if expected is None:
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def sample(rng, d, steps, kind):
    state = tuple(rng.randint(-30, 30) for _ in range(d))
    schedule = []
    for phase in range(steps):
        permutation = list(range(d))
        rng.shuffle(permutation)
        rows = []
        for i in range(d):
            bias = rng.randint(-17, 17)
            if kind == 0:
                row = [rng.choice((-3, -2, -1, 1, 2, 3)) for _ in range(d)]
            elif kind == 1:
                row = [0] * d
                for _ in range(rng.randint(1, 3)):
                    row[rng.randrange(d)] += rng.choice((-2, -1, 1, 2))
            elif kind == 2:
                row = [0] * d
                row[permutation[i]] = rng.choice((-1, 1))
            elif kind == 3:
                row = [rng.randint(-2, 2) for _ in range(d)]
                if phase == steps // 2 or rng.randrange(5) == 0:
                    row = [0] * d
            elif kind == 4:
                row = [rng.randint(-2, 2) for _ in range(i)] + [1] + [0] * (d - i - 1)
            elif kind == 5:
                row = [int(j == permutation[i]) for j in range(d)]
                bias = 0
            else:
                row = [rng.randint(-1_000_000, 1_000_000) for _ in range(d)]
                bias = rng.choice((-1_000_000, 0, 1_000_000))
            rows.append(tuple(row) + (bias,))
        schedule.append(tuple(rows))
    return state, tuple(schedule)


def random_checks():
    rng = Random(93814)
    for job in range(448):
        d = rng.randint(1, 16 if job % 9 == 0 else 7)
        steps = rng.randint(1, 16 if job % 13 == 0 else 4)
        state, schedule = sample(rng, d, steps, job % 7)
        # The bounds keep even the densest signed products below 4096 bits.
        ticks = (0, 1, steps - 1, steps, steps + 1, 2 * steps,
                 rng.randint(1, 64), rng.randint(17, 75))[job % 8]
        verify(state, schedule, ticks)
    for d in range(1, 17):
        for kind in (0, 1, 2, 4):
            state, schedule = sample(rng, d, 2, kind)
            verify(state, schedule, 2 * (2*d + 3) + 1)


def periodic_cases():
    # Full periods translate by (2, -1, 7). The two steps do not commute.
    schedule = (((0, 1, 0, 2), (1, 0, 0, -3), (1, 0, 1, 0)),
                ((0, 1, 0, 5), (1, 0, 0, -3), (0, -1, 1, 4)))
    state = (-7, 4, 2)
    for t in (0, 1, 2, 3, 8, 10**15 - 1, 10**15):
        q, r = divmod(t, 2)
        x, y, z = -7 + 2*q, 4 - q, 2 + 7*q
        verify(state, schedule, t, (y + 2, x - 3, z + x) if r else (x, y, z))
    assert simulate(state, schedule, 2) != simulate(state, schedule[::-1], 2)

    # A reset makes the repeated increments start strictly after the origin.
    step = ((1, 1, 0, 0, 0), (0, 0, 1, 0, 0),
            (0, 1, 0, 0, 0), (0, 0, 0, 0, 0))
    for t in (4, 17, 10**15 - 1, 10**15):
        q, r = divmod(t, 2)
        y, z = (-2, 4) if r else (4, -2)
        verify((1, 4, -2, 7), (step,), t, (1 + 2*q + 4*r, y, z, 0))

    # Second differences repeat after a reset, first differences never do.
    step = ((1, 1, 0, 0, -3), (0, 1, 0, 0, 1),
            (0, 0, -1, 0, 0), (0, 0, 0, 0, -4))
    for t in (6, 11, 10**15 - 1, 10**15):
        verify((10, 2, 5, 7), (step,), t,
               (10 - t + comb(t, 2), t + 2, (-1)**t * 5, -4))


def recurrence_cases():
    # A chain of simultaneous integrators produces successive binomials.
    for d in (3, 8, 16):
        step = tuple(tuple(int(j in (i - 1, i)) for j in range(d)) + (int(i == 0),)
                     for i in range(d))
        t = 10**15
        verify((0,) * d, (step,), t, tuple(comb(t, i + 1) for i in range(d)))

    # Three disjoint rings have a common period of 105. Their joint orbit
    # also has a drifting field. No short increment cycle is visible.
    initial = tuple(i*i - 30 for i in range(16))
    t = 10**15 - 29
    expected = []
    rows = []
    for begin, size in ((0, 5), (5, 7), (12, 3)):
        ring = initial[begin:begin+size]
        r = t % size
        expected.extend(ring[r:] + ring[:r])
        for j in range(size):
            src = begin + (j + 1) % size
            rows.append(tuple(int(i == src) for i in range(16)) + (0,))
    rows.append((0,) * 15 + (1, -11))
    verify(initial, (tuple(rows),), t, tuple(expected) + (initial[-1] - 11*t,))

    # Dependent columns need not lead with a unit pivot.
    for t in (6, 15, 49):
        step = ((2, 0, 0, 3), (0, -3, 0, -8), (0, 0, 4, 6))
        verify((6, 2, -9), (step,), t, (9 * 2**t - 3, 4 * (-3)**t - 2, -7 * 4**t - 2))
    verify((9,), (((-1, 17),), ((-1, 14),)), 10**15, (9 - 3 * (10**15 // 2),))
    verify((9,), (((-1, 17),),), 10**15 - 1, (8,))


def adverse_cases():
    # Exhaust both coordinates' small signed linear parts, including
    # deficient ranks, vanishing leading coordinates and opposite pivots.
    for a, b, c, d in product((-1, 0, 1), repeat=4):
        verify((-6, 2), (((a, b, 1), (c, d, -3)),), 31)

    # The rotation below has order six, beyond the three sampled periods.
    orbit = ((5, 2), (3, 5), (-2, 3), (-5, -2), (-3, -5), (2, -3))
    for t in range(10**15 - 5, 10**15 + 1):
        verify(orbit[0], (((1, -1, 0), (1, 0, 0)),), t, orbit[t % 6])

    # The first coordinate is unchanged for 15 periods before it starts
    # moving. No scalar observation is an adequate repetition certificate.
    rows = [tuple(int(j == i + 1) for j in range(16)) + (0,) for i in range(15)]
    rows.append((0,) * 15 + (1, 1))
    for t in (14, 15, 16, 17, 10**15):
        verify((0,) * 16, (tuple(rows),), t, tuple(max(0, t + i - 15) for i in range(16)))

    # The first two increment vectors differ at just one entry, -1 and -2.
    # Equal integer hashes in CPython cannot stand in for value equality.
    verify((0, 7), (((2, 0, -1), (0, 1, 0)),), 59, (1 - 2**59, 7))

    # Unequal pivots and large signed products, still within the input bound.
    factors = (999983, -999979, 999961)
    step = tuple(tuple(a if i == j else 0 for j in range(3)) + (0,)
                 for i, a in enumerate(factors))
    state = (-1_000_000, 3, 1_000_000)
    expected = tuple(x * a**201 for x, a in zip(state, factors))
    assert max(x.bit_length() for x in expected) <= 4096
    verify(state, (step,), 201, expected)

    # Uneven tails of a periodically changing acceleration after a transient.
    for width in (3, 4, 6):
        ring = tuple(i*i + 2 for i in range(width))
        d = width + 3
        step = [(1, 1) + (0,) * (d - 1), (0, 1) + (0,) * (d - 2) + (1,)]
        for i in range(width):
            src = 2 + (i + 1) % width
            step.append(tuple(int(j == src) for j in range(d)) + (0,))
        step.append((0,) * d + (-1,))
        for tail in range(width):
            n = 10**14 * width + tail
            goal = (comb(n + 1, 2), n + 1) + ring[tail:] + ring[:tail] + (-1,)
            verify((0, 1) + ring + (9,), (tuple(step),), n, goal)


if __name__ == "__main__":
    random_checks()
    periodic_cases()
    recurrence_cases()
    adverse_cases()
    print("Passed 512 random schedules, 81 signed maps and exact checks through 10**15 ticks.")
