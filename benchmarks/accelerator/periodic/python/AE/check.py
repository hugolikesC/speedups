"""Independent tick simulation and closed forms for distant horizons."""

import sys
from itertools import product
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def direct(state, schedule, ticks):
    for tick in range(ticks):
        output = []
        for row in schedule[tick % len(schedule)]:
            total = row[-1]
            for j in range(len(state)):
                total += row[j] * state[j]
            output.append(total)
        state = tuple(output)
    return state


def check(state, schedule, ticks, expected=None):
    if expected is None:
        assert ticks <= 640
        expected = direct(state, schedule, ticks)
    got = advance(state, schedule, ticks)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected, (state, schedule, ticks, expected, got)


def random_schedule(seed):
    rng = Random(seed)
    width = rng.randint(1, 9) if seed % 29 else 16
    length = rng.randint(1, 6) if seed % 31 else 16
    state = tuple(rng.randrange(-12, 13) for _ in range(width))
    schedule = []
    kind = seed % 8
    for t in range(length):
        perm = list(range(width))
        rng.shuffle(perm)
        step = []
        for i in range(width):
            row = [0] * width
            bias = rng.randint(-5, 5)
            if kind == 0:
                row = [rng.choice((-2, -1, 1, 2)) for _ in row]
            elif kind == 1:
                for _ in range(rng.randrange(3)):
                    row[rng.randrange(width)] = rng.choice((-2, -1, 1, 2))
            elif kind == 2:
                row[perm[i]] = 1
                bias = 0
            elif kind == 3:
                if t != length // 2:
                    row = [rng.randint(-1, 1) for _ in row]
            elif kind == 4:
                if rng.randrange(4):
                    row[perm[i]] = rng.choice((-1, 1))
            elif kind == 5:
                row[i] = 1
                for j in range(i):
                    row[j] = rng.randint(-1, 1)
            elif kind == 6:
                row[i] = rng.choice((-1, 1))
                if i:
                    row[i - 1] = rng.choice((-1, 1))
            else:
                row = [rng.choice((-1, 0, 0, 0, 1)) for _ in row]
            step.append(tuple(row + [bias]))
        schedule.append(tuple(step))

    period_count = rng.choice((0, 1, 2, 3, width + 1, width + 3, 2 * width + 7))
    ticks = period_count * length + rng.randrange(length)
    if seed % 19 == 0:
        ticks = 0
    check(state, tuple(schedule), ticks)


def hand_cases():
    # Swap, then add the first field and four to the second, then swap back.
    swap = ((0, 1, 0), (1, 0, 0))
    accumulate = ((1, 0, 0), (1, 1, 4))
    schedule = swap, accumulate, swap
    state = (3, -9)
    check(state, schedule, 0, state)
    check(state, schedule, 2, (-9, -2))
    check(state, schedule, 3, (-2, -9))
    for ticks in (10**15 - 2, 10**15 - 1, 10**15):
        n, r = divmod(ticks, 3)
        a = 3 - 5 * n
        check(state, schedule, ticks, ((a, -9), (-9, a), (-9, a - 5))[r])

    # A reset after an observed period must not be moved ahead of its prefix.
    reset = ((0, 0, 18), (0, 0, -11))
    check(state, (swap, reset), 10**15 - 1, (-11, 18))
    check((4,), (((-2, 3),),), 4090, (1 + 3 * 2**4090,))
    check((-6,), (((-1, 4),), ((-1, 7),)), 10**15 - 1,
          (10 - 3 * ((10**15 - 1) // 2),))
    check((0, 0), (((1_000_000, -1_000_000, 0),) * 2,), 10**15, (0, 0))
    for a, b, c, d in product((-1, 0, 1), repeat=4):
        step = ((a, b, -3), (c, d, 1))
        check(state, (swap, step), 61)


def sparse_dependencies():
    d = 16
    rows = [tuple(int(i == j) for j in range(d)) + (0,) for i in range(d)]
    rows[0], rows[-1] = rows[-1], rows[0]
    swap = tuple(rows)
    rows[0] = (0,) * (d - 1) + (-2, 3)
    # Only field zero varies at boundaries, but its change passes through
    # the last field in the middle of the period. The prefix exposes it.
    state = tuple(range(4, 4 + d))
    turns = 4001
    expected = (state[-1],) + state[1:-1] + (1 + 3 * (-2)**turns,)
    check(state, (swap, tuple(rows)), 2 * turns + 1, expected)

    # Activation can advance one new vertex per period before stopping.
    shift = tuple(tuple(int(j == i - 1) for j in range(d)) + (int(i == 0),)
                  for i in range(d))
    check((0,) * d, (shift,), 10**15, (1,) * d)


def long_chains():
    d = 16
    initial = tuple(i - 8 for i in range(d))

    # A chain of simultaneous sums grows by binomial coefficients.
    step = tuple(tuple(int(j in (i, i - 1)) for j in range(d))
                 + (3 if i == 0 else 0,) for i in range(d))
    n = 10**15
    answer = tuple(sum(comb(n, k) * initial[i - k] for k in range(i + 1))
                   + 3 * comb(n, i + 1) for i in range(d))
    check(initial, (step,), n, answer)

    # With a negative diagonal the powers alternate. This reaches the
    # general recurrence with sixteen independent vectors of changes.
    signed = tuple(tuple(int(j == i - 1) - int(j == i) for j in range(d))
                   + (0,) for i in range(d))
    n -= 1
    answer = tuple(sum((-1 if (n - k) % 2 else 1) * comb(n, k) * initial[i - k]
                       for k in range(i + 1)) for i in range(d))
    check(initial, (signed,), n, answer)

    # The first three fields change transiently. One further counter keeps
    # accumulating a fixed amount and the remaining fields are unchanged.
    rows = [tuple(int(i == j) for j in range(d)) + (0,) for i in range(d)]
    rows[0] = (0,) * d + (17,)
    rows[1] = (1,) + (0,) * (d - 1) + (-5,)
    rows[2] = (0, 1) + (0,) * (d - 2) + (2,)
    rows[3] = rows[3][:-1] + (7,)
    check(initial, (tuple(rows),), n, (17, 12, 14, initial[3] + 7 * n) + initial[4:])


def independent_cycles():
    # Disjoint rotating components have a combined period longer than
    # their dimension. Compute each answer from just its own component.
    n = 10**15 - 29
    initial = tuple(3 * j - 1 for j in range(16))
    rows = []
    answer = []
    for size in (3, 5, 7, 1):
        start = len(rows)
        turns, tail = divmod(n, size)
        increments = tuple(j + 1 - size for j in range(size))
        for i in range(size):
            source = start + (i - 1) % size
            rows.append(tuple(int(j == source) for j in range(16)) + (increments[i],))
            partial = sum(increments[(i - h) % size] for h in range(tail))
            answer.append(initial[start + (i - tail) % size]
                          + turns * sum(increments) + partial)
    check(initial, (tuple(rows),), n, tuple(answer))


if __name__ == "__main__":
    hand_cases()
    sparse_dependencies()
    long_chains()
    independent_cycles()
    for seed in range(768):
        random_schedule(seed)
    print("Passed 768 random schedules, 81 signed matrices and all closed forms.")
