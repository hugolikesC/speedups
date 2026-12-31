"""Deterministic direct comparisons and exact large-horizon checks."""

from itertools import product
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def direct(state, schedule, ticks):
    for tick in range(ticks):
        result = []
        for row in schedule[tick % len(schedule)]:
            total = row[-1]
            for j in range(len(state)):
                total += row[j] * state[j]
            result.append(total)
        state = tuple(result)
    return state


def check(state, schedule, ticks, answer=None):
    if answer is None:
        answer = direct(state, schedule, ticks)
    got = advance(state, schedule, ticks)
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == answer, (state, schedule, ticks, answer, got)


def given():
    rotate = ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0))
    state = (10, -2, 7)
    check(state, (rotate,), 0, state)
    check(state, (rotate,), 1, (-2, 7, 10))
    check(state, (rotate,), 2, (7, 10, -2))
    check(state, (rotate,), 3, state)
    check((0,), (((1, 0),),), 38, (0,))
    check((2,), (((-2, 3),),), 2033, (1 + (-2)**2033,))
    check((-10**6,), (((10**6, -10**6),),), 9)

    # Reset after a dense step. Starting again mid-period uses a different map.
    reset = ((0, 0, 0, 8), (0, 0, 0, -6), (0, 0, 0, 1))
    mix = ((1, 2, 3, 5), (1, 1, -2, 3), (-1, 3, -1, 2))
    for ticks in (1, 2, 3, 4, 12, 15, 16, 17, 35, 84):
        check(state, (mix, reset, rotate), ticks)

    # A cycle with a non-unit multiplier and a dependency ending in a reset.
    routed = ((0, -2, 0, 0, 0, 4), (0, 0, 3, 0, 0, -3),
              (1, 0, 0, 0, 0, 1), (0, 0, 0, 0, 0, -7), (0, 0, 0, 3, 0, -1))
    for ticks in range(5, 20):
        check((4, -1, 3, 0, 10), (routed,), ticks)


def routes():
    # Enumerate all 7**3 signed copies and resets for three fields.
    for choices in product(range(-3, 4), repeat=3):
        rows = []
        for offset, source in zip((1, -3, 2), choices):
            row = [0, 0, 0, offset]
            if source:
                row[abs(source) - 1] = 1 if source > 0 else -1
            rows.append(tuple(row))
        check((2, 5, -7), (tuple(rows),), 13)
    # The horizon ends before the first output reaches the reset row.
    chain = tuple(tuple(int(j == i + 1) for j in range(8)) + (i,) for i in range(8))
    check(tuple(range(8)), (chain,), 5)


def make_step(rng, d, kind):
    order = list(range(d))
    rng.shuffle(order)
    rows = []
    for i in range(d):
        row = [0] * d
        offset = rng.randint(-15, 15)
        if kind == 0:
            row = [rng.choice((-3, -1, 1, 2)) for _ in row]
        elif kind == 1:
            for _ in range(rng.randrange(4)):
                row[rng.randrange(d)] = rng.choice((-2, -1, 1, 2))
        elif kind == 2:
            row[order[i]] = 1
            offset = 0
        elif kind == 3:
            row[rng.randrange(d)] = rng.choice((-2, -1, 1, 2))
        elif kind == 4:
            row[i] = 1
            if i:
                row[i - 1] = rng.choice((-1, 0, 1))
        elif kind == 5:
            row = [rng.randint(-1, 1) for _ in row]
        # kind 6 sets every output to an independent constant.
        rows.append(tuple(row) + (offset,))
    return tuple(rows)


def random_cases():
    rng = Random(290473)
    for test in range(720):
        d = 16 if test % 53 == 0 else rng.randint(1, 8)
        period = 16 if test % 47 == 0 else rng.randint(1, 6)
        state = tuple(rng.randint(-10**6, 10**6) for _ in range(d))
        kind = test % 9
        schedule = tuple(make_step(rng, d, kind if kind < 7 else rng.randrange(7))
                         for _ in range(period))
        cycles = rng.choice((0, 1, 3, 4, 5, 6, 7, 9, 13, 15))
        ticks = 0 if test % 31 == 0 else cycles * period + rng.randrange(period)
        check(state, schedule, ticks)


def long_runs():
    # A complete period sends (x, y) to (x + 3, y + 3*x + 4).
    work = ((1, 0, 2), (1, 1, 0))
    finish = ((1, 0, 1), (2, 1, 0))
    for ticks in (10**15, 10**15 - 1):
        q, tail = divmod(ticks, 2)
        x = 2 + 3 * q
        y = -7 + 10 * q + 9 * q * (q - 1) // 2
        check((2, -7), (work, finish), ticks, (x + 2, y + x) if tail else (x, y))

    # Every three ticks add two to each of the first three fields.
    # The fifth field sees a reset and the sixth depends on the old first.
    pipeline = ((0, 1, 0, 0, 0, 0, 1), (0, 0, 1, 0, 0, 0, 2),
                (1, 0, 0, 0, 0, 0, -1), (0, 0, 0, 0, 0, 0, 7),
                (0, 0, 0, 2, 0, 0, 5), (-1, 0, 0, 0, 0, 0, 4))
    q = (10**15 - 1) // 3
    check((5, -3, 6, -1, 0, 2), (pipeline,), 10**15,
          (-2 + 2*q, 8 + 2*q, 4 + 2*q, 7, 19, -1 - 2*q))

    # One period is F(x,y) = (4-y, x-y+7). F squared gives
    # (y-x-3, 4-x) and F cubed is identity. The final shift is essential.
    shift = ((1, 0, 2), (0, 1, -1))
    turn = ((0, -1, 3), (1, -1, 4))
    check((8, -3), (shift, turn), 10**15 - 5, (-12, -5))

    # Quadratic growth plus a sign flip. Third differences alternate.
    toggle = ((1, 0, 0, 1), (1, 1, 0, 0), (0, 0, -1, 0))
    n = 10**15 - 1
    check((0, 0, 9), (toggle,), n, (n, n * (n - 1) // 2, -9))

    # Pascal's identity gives field j as the binomial coefficient C(n,j+1).
    d = 6
    pascal = tuple(tuple(int(j == i or j == i - 1) for j in range(d)) + (int(i == 0),)
                   for i in range(d))
    n = 10**9 + 11
    check((0,) * d, (pascal,), n, tuple(comb(n, j + 1) for j in range(d)))

    # A two-step delay followed by translation. After two steps the last
    # fields depend on both initial counters, regardless of their own starts.
    delay = ((1, 0, 0, 0, 3), (0, 1, 0, 0, -1), (1, 1, 0, 0, 0), (0, 0, 1, 0, 4))
    n = 10**15 - 3
    check((4, 7, 0, -1), (delay,), n, (4 + 3*n, 7 - n, 9 + 2*n, 11 + 2*n))


if __name__ == "__main__":
    given()
    routes()
    random_cases()
    long_runs()
    print("Passed direct examples, 343 signed routes, 720 random schedules and 7 analytical long runs")
