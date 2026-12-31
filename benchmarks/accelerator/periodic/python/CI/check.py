"""Compare the jump with literal updates and independently derived totals."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def literal(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        current = []
        for row in schedule[phase]:
            value = row[-1]
            for i in range(len(state)):
                value += row[i] * state[i]
            current.append(value)
        state = tuple(current)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def verify(state, schedule, ticks, expected=None):
    assert 1 <= len(state) <= 16 and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert all(len(step) == len(state) for step in schedule)
    assert all(len(row) == len(state) + 1 and
               all(type(x) is int and abs(x) <= 1_000_000 for x in row)
               for step in schedule for row in step)
    if expected is None:
        assert ticks <= 180
        expected = literal(state, schedule, ticks)
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, result, expected)


def row_step(rng, size, kind):
    sources = list(range(size))
    rng.shuffle(sources)
    rows = []
    for i in range(size):
        row = [0] * size
        if kind == "dense":
            row = [rng.choice((-3, -1, 1, 2)) for _ in row]
        elif kind == "permutation":
            row[sources[i]] = rng.choice((-1, 1))
        elif kind == "links":
            row[rng.randrange(size)] = rng.choice((-1, 0, 1, 1))
        elif kind == "triangular":
            row[i] = rng.choice((-1, 0, 1))
            for j in range(i):
                if rng.randrange(3) == 0:
                    row[j] = rng.randint(-3, 3)
        elif kind == "drift":
            row[i] = 1
            if i:
                row[i - 1] = rng.choice((-2, -1, 1, 2))
        elif kind == "translation":
            row[i] = 1
        elif kind == "reflection":
            # I - 2uv' with u all ones and sum(v) = 1.
            weights = [1] * (size - 1) + [2 - size]
            row = [-2 * v for v in weights]
            row[i] += 1
        else:
            assert kind == "reset"
        rows.append(tuple(row) + (rng.randint(-17, 17),))
    return tuple(rows)


def random_cases():
    rng = Random(907223)
    kinds = ("dense", "permutation", "links", "triangular", "drift", "translation", "reflection")
    for case in range(490):
        size = 16 if case % 41 == 0 else rng.randint(1, 7)
        length = 16 if case % 37 == 0 else rng.randint(1, 6)
        kind = kinds[case % len(kinds)]
        initial = tuple(rng.randint(-40, 40) for _ in range(size))
        phases = [kind] * length
        if kind == "dense":
            # Include dense intermediate maps but keep repeated periods bounded.
            phases[rng.randrange(length)] = "reset"
        elif kind == "reflection":
            phases = ["translation"] * length
            phases[rng.randrange(length)] = "reflection"
        schedule = tuple(row_step(rng, size, k) for k in phases)
        ticks = rng.randrange(91)
        verify(initial, schedule, ticks)
        if case < 50:
            for horizon in (0, length - 1, length, 2 * length + 1, 3 * length + 1):
                verify(initial, schedule, horizon)


def dense_cases():
    # Every row adds the same weighted sum of fields. The weights add to
    # zero, so a shared increment cannot feed back into the next such sum.
    rng = Random(20841)
    for _ in range(60):
        size = rng.randint(2, 10)
        initial = tuple(rng.randint(-31, 31) for _ in range(size))
        schedule = []
        for _ in range(rng.randint(2, 5)):
            weights = [rng.choice((-4, -2, 2, 4)) for _ in range(size - 1)]
            weights.append(-sum(weights))
            schedule.append(tuple(
                tuple(v + int(i == j) for j, v in enumerate(weights)) + (rng.randint(-8, 8),)
                for i in range(size)
            ))
        verify(initial, tuple(schedule), rng.randint(30, 130))


def boundaries():
    exchange = ((0, 1, 0), (1, 0, 0))
    shift = ((1, 0, 3), (0, 1, -2))
    reset = ((0, 0, 7), (0, 0, -5))
    verify((13, 29), (exchange, shift), 1, (29, 13))
    verify((13, 29), (exchange, shift), 2, (32, 11))
    verify((13, 29), (shift, exchange), 2, (27, 16))
    for t in (0, 1, 2, 3, 4, 7, 8, 15, 16, 17, 31, 32, 65):
        verify((13, 29), (exchange, reset, shift), t)
        verify((13, 29), (reset, shift, ((0, 0, 0), (1, 1, 2)), exchange), t)
        verify((13, 29), (exchange, ((0, 0, 0), (0, 1, 2)), shift), t)
        verify((1_000_000,), (((-2, -1_000_000),),), t)
        verify((5, -4), (((1, 1, 0), (0, 1, -2)),), t)
    # A chain that needs two shifts before both overwritten fields settle.
    chain = ((0, 1, 0, 7), (0, 0, 1, -4), (0, 0, 1, 0))
    verify((1, 2, 3), (chain,), 100, (6, -1, 3))


def large_cases():
    n = 10**15
    # Every two reflections add three. The last unmatched step reverses it.
    verify((7,), (((-1, 4),), ((-1, 7),)), n - 1, (4 - 7 - 3 * ((n - 1) // 2),))

    # Every three simultaneous rotations add three to each coordinate.
    rotate = ((0, 1, 0, 1), (0, 0, 1, -2), (1, 0, 0, 4))
    q, r = divmod(n, 3)
    prefix = ((4, -9, 11), (-8, 9, 8), (10, 6, -4))[r]
    verify((4, -9, 11), (rotate,), n, tuple(v + 3 * q for v in prefix))

    # One complete period adds two to stock, three times opening stock
    # plus six to the total, and subtracts three from the final field.
    steps = (((1, 0, 0, 3), (1, 1, 0, 0), (0, 0, 1, 1)),
             ((1, 0, 0, -1), (2, 1, 0, 0), (0, 0, 1, -4)))
    q = (n - 1) // 2
    stock = 5 + 2 * q
    total = -8 + 21 * q + 3 * q * (q - 1)
    verify((5, -8, 4), steps, n - 1, (stock + 3, total + stock, 5 - 3 * q))

    # The dense linear part squares to identity. Each pair of steps
    # adds twice the bias minus eight to every coordinate.
    bias = (0, 1, 2, 3, -4)
    dense = tuple(tuple(int(i == j) - 2 * v for j, v in enumerate((1, 1, 1, -1, -1)))
                  + (b,) for i, b in enumerate(bias))
    start = (1, 2, 3, 4, 5)
    verify(start, (dense,), n, tuple(x + n * (b - 4) for x, b in zip(start, bias)))

    # Alternating signs disappear only after squaring. At odd t the
    # second field is t times the initial first field minus its own start.
    alternating = ((-1, 0, 0), (1, -1, 0))
    verify((2, 3), (alternating,), n - 1, (-2, 2 * (n - 1) - 3))

    # Powers of two keep this period coupled. Every three steps restore
    # the first two fields and add three to the last one.
    coupled = ((0, 1, 0, 0), (-1, -1, 0, 0), (1, 0, 1, 1))
    q, r = divmod(n - 2, 3)
    x, y, z = ((5, -8, 10), (-8, 3, 16), (3, 5, 9))[r]
    verify((5, -8, 10), (coupled,), n - 2, (x, y, z + 3 * q))

    # Pascal's identity gives the entire sixteen-field chain.
    chain = tuple(tuple(int(j == i or j + 1 == i) for j in range(16)) + (int(i == 0),)
                  for i in range(16))
    verify((0,) * 16, (chain,), n, tuple(comb(n, i + 1) for i in range(16)))


if __name__ == "__main__":
    random_cases()
    dense_cases()
    boundaries()
    large_cases()
    print("Passed 550 random schedules, boundary checks and seven analytical long runs.")
