"""Independent simultaneous simulation and analytical long-run checks."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 128
    phase = 0
    for _ in range(ticks):
        updated = []
        for row in schedule[phase]:
            total = row[-1]
            for j in range(len(state)):
                total += row[j] * state[j]
            updated.append(total)
        state = tuple(updated)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check(state, schedule, ticks, expected=None):
    d = len(state)
    assert 1 <= d <= 16 and 1 <= len(schedule) <= 16 and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert len(step) == d
        for row in step:
            assert len(row) == d + 1 and all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    if expected is None:
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, expected, actual)


def random_step(rng, d, kind):
    order = list(range(d))
    rng.shuffle(order)
    rows = []
    for i in range(d):
        row = [0] * d
        if kind == 0:
            row = [rng.randint(-2, 2) for _ in range(d)]
        elif kind == 1:
            for k in rng.sample(range(d), rng.randint(1, min(3, d))):
                row[k] = rng.choice((-2, -1, 1, 2))
        elif kind == 2:
            if i and rng.randrange(2):
                row[order[i]] = 1
        elif kind == 3:
            row[order[i]] = 1
        elif kind == 4:
            row[order[i]] = rng.choice((-1, 1))
        elif kind == 5:
            row[i] = 1
        # Kind six resets every field simultaneously.
        rows.append(tuple(row) + (0 if kind == 3 else rng.randint(-8, 8),))
    return tuple(rows)


def random_checks():
    rng = Random(67031)
    for case in range(512):
        d = rng.randint(1, 16 if case % 5 == 0 else 7)
        size = rng.randint(1, 16)
        state = tuple(rng.randint(-500, 500) for _ in range(d))
        kind = case % 8
        if kind == 7:
            schedule = tuple(random_step(rng, d, rng.randrange(7)) for _ in range(size))
        else:
            schedule = tuple(random_step(rng, d, kind) for _ in range(size))
        shape = (case // 8) % 5
        if shape == 0:
            schedule = (schedule[0],) * size
        elif shape == 1 and size >= 3:
            schedule = schedule[:1] + schedule[1:-1] + schedule[:1]
        elif shape == 2:
            schedule = tuple(schedule[i // 3] for i in range(size))
        elif shape == 3 and size > 1:
            schedule = schedule[:size // 2] * 2
        p = len(schedule)
        ticks = rng.choice((0, 1, p - 1, p, p + 1, 2 * p + 1, 5 * p - 1, rng.randint(5, 97)))
        check(state, schedule, ticks)


def run_boundaries():
    # A and B do not commute. Equal updates can cross a period boundary.
    a = ((1, 1, 1), (0, 1, 0))
    b = ((0, 1, -2), (1, 0, 3))
    c = ((0, 0, 9), (1, 0, -1))
    for schedule in ((a, a, b, a, a, a), (a,) * 7 + (b,) + (a,) * 8,
                     (a,) * 3 + (c,) * 5 + (b,) * 4 + (a,) * 4,
                     (b,) + (c,) * 12 + (a,) * 3, (a, a, b, b) * 4):
        for ticks in range(3 * len(schedule) + 4):
            check((7, -5), schedule, ticks)
        for ticks in (65, 87, 121):
            check((7, -5), schedule, ticks)
    for ticks in (0, 1, 4, 5, 17, 37, 83):
        check((-10**6, 10**6), (((0, 1, -10**6), (1, 0, 10**6)),), ticks)


def long_checks():
    # Five increments of x per period. Exactly one observation of x,
    # immediately after the second increment, goes into the running sum.
    inc = ((1, 0, 1), (0, 1, 0))
    observe = ((1, 0, 0), (1, 1, 0))
    schedule = (inc, inc, observe, inc, inc, inc)
    for ticks in range(10**15 - 5, 10**15 + 1):
        turns, tail = divmod(ticks, 6)
        x = -7 + 5 * turns
        y = 13 - 5 * turns + 5 * turns * (turns - 1) // 2
        if tail >= 3:
            y += x + 2
        x += tail - int(tail >= 3)
        check((-7, 13), schedule, ticks, (x, y))

    # Powers for five initial increments and each possible finishing phase
    # must agree with the twelve increments per complete original period.
    schedule = (inc,) * 5 + (observe,) * 4 + (inc,) * 7
    for ticks in range(10**15 - 15, 10**15 + 1):
        turns, tail = divmod(ticks, 16)
        x = 3 + 12 * turns
        y = -2 + 4 * (8 * turns + 6 * turns * (turns - 1))
        observations = min(4, max(0, tail - 5))
        answer = (x + tail - observations, y + observations * (x + 5))
        check((3, -2), schedule, ticks, answer)

    # A one-time reset, an alternating signal and a quadratic running sum.
    mixed = ((-1, 0, 0, 0, 0), (0, 1, 0, 0, 1),
             (1, 1, 1, 1, 0), (0, 0, 0, 0, 0))
    for n in (10**15 - 1, 10**15):
        total = 4 + 17 + 6 * n + n * (n - 1) // 2 + (9 if n & 1 else 0)
        check((9, 6, 4, 17), (mixed,), n, (-9 if n & 1 else 9, 6 + n, total, 0))

    # Repeated partial sums of one yield adjacent binomial coefficients.
    n = 10**15 - 19
    cascade = tuple(tuple(int(j == i or j == i - 1) for j in range(8)) + (int(i == 0),)
                    for i in range(8))
    expected = []
    value = 1
    for k in range(1, 9):
        value = value * (n - k + 1) // k
        expected.append(value)
    check((0,) * 8, (cascade,) * 16, n, tuple(expected))

    # Two independent rotations have a joint orbit longer than the probe.
    order = (1, 2, 3, 4, 5, 6, 0, 8, 9, 10, 11, 12, 13, 14, 15, 7)
    rotate = tuple(tuple(int(j == k) for j in range(16)) + (0,) for k in order)
    initial = tuple(range(16))
    expected = ()
    for block in (initial[:7], initial[7:]):
        _, shift = divmod(n, len(block))
        expected += block[shift:] + block[:shift]
    check(initial, (rotate,), n, expected)

    # Squaring this dense linear map doubles both coordinates.
    check((7, -3), (((1, 1, 0), (1, -1, 0)),), 2001, (4 << 1000, 10 << 1000))
    check((3,), (((-2, 3),),), 2001, (1 - (1 << 2002),))
    check((17,), (((-1, 2),), ((-1, 5),)), 10**15, (17 + 3 * (10**15 // 2),))


if __name__ == "__main__":
    random_checks()
    run_boundaries()
    long_checks()
