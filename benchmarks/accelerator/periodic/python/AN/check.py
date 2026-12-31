"""Direct comparisons and independent formulas for long affine runs."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def literal(initial, schedule, ticks):
    current = initial
    for t in range(ticks):
        updated = []
        for row in schedule[t % len(schedule)]:
            result = row[-1]
            for i in range(len(current)):
                result += row[i] * current[i]
            updated.append(result)
        current = tuple(updated)
    return current


def check(state, schedule, ticks, expected=None):
    d = len(state)
    assert 1 <= d <= 16 and 1 <= len(schedule) <= 16 and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    for step in schedule:
        assert len(step) == d
        for row in step:
            assert len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    if expected is None:
        assert ticks <= 160
        expected = literal(state, schedule, ticks)
    answer = advance(state, schedule, ticks)
    assert type(answer) is tuple and len(answer) == d
    assert all(type(x) is int for x in answer)
    assert answer == expected, (state, schedule, ticks, answer, expected)


def random_schedules():
    rng = Random(392178)
    for case in range(480):
        d = rng.choice((1, 2, 3, 4, 5, 7, 9, 12, 16))
        length = rng.choice((1, 1, 2, 3, 4, 7, 11, 16))
        state = tuple(rng.randrange(-19, 20) for _ in range(d))
        schedule = []
        for k in range(length):
            style = case % 6 if case % 6 != 5 else rng.randrange(5)
            indices = list(range(d))
            rng.shuffle(indices)
            step = []
            for i in range(d):
                row = [0] * d
                if style == 0:
                    row = [rng.choice((-2, -1, 1, 2)) for _ in row]
                elif style == 1:
                    row[indices[i]] = rng.choice((-1, 1))
                elif style == 2:
                    for _ in range(2):
                        row[rng.randrange(d)] = rng.choice((-2, -1, 1, 2))
                elif style == 3:
                    if k != length // 2:
                        row[i] = 1
                        row[indices[i]] += 1
                else:
                    if rng.randrange(5):
                        row[rng.randrange(d)] = rng.choice((-2, -1, 1, 2))
                row.append(rng.randrange(-7, 8))
                step.append(tuple(row))
            schedule.append(tuple(step))
        schedule = tuple(schedule)
        ticks = (0, 1, length - 1, length, length + 1, 6 * length, 7 * length + 1,
                 rng.randint(1, 160), rng.randint(81, 160))[case % 9]
        check(state, schedule, ticks)
        if case % 4 == 0:
            check(state, schedule, rng.randrange(81, 161))


def boundaries():
    # A noncommuting pair with a partial last period.
    shift = ((1, 0, 3), (0, 1, -2))
    swap = ((0, 1, 0), (1, 0, 0))
    for steps in ((shift, swap), (swap, shift)):
        for ticks in (0, 1, 2, 3, 11, 12, 13, 14, 15, 27, 101):
            check((3, 11), steps, ticks)

    # The last component resets immediately. Its obsolete differences must
    # not survive the certificate for a quadratic first pair.
    reset = ((1, 0, 0, 1), (1, 1, 0, 0), (0, 0, 0, 5))
    for ticks in (6, 7, 8, 11, 61):
        check((0, 2, -2), (reset,), ticks, (ticks, 2 + comb(ticks, 2), 5))

    # Trace two, but the forward differences keep growing.
    check((1, 2), (((2, 1, 1), (1, 0, -2)),), 130)
    for scale in (-3, -1, 0, 1, 2):
        for ticks in (1, 3, 7, 31):
            check((7,), (((scale, -4),),), ticks)
    check((1000000, -1000000), (((-1000000, 1, 0), (2, 3, -1000000)),), 61)


def long_runs():
    # After a full period x gains 2, y gains x + 2, z gains x + y + 7.
    ticks = 10**15
    a = ((1, 0, 0, 0, 3), (1, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0, 0, 0, 0, 97))
    b = ((1, 0, 0, 0, -1), (0, 1, 0, 0, 2), (0, 1, 1, 0, 0), (0, 0, 0, 1, 0))
    c = ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 0, 1, 0, 7), (0, 0, 0, 1, 0))
    n, remainder = divmod(ticks, 3)
    assert remainder == 1
    x, y, z = -5, 9, 4
    sx = x + 2 * n
    sy = y + n * (x + 2) + 2 * comb(n, 2)
    sz = z + n * (x + y + 7) + (x + 4) * comb(n, 2) + 2 * comb(n, 3)
    check((x, y, z, -9), (a, b, c), ticks, (sx + 3, sy + sx, sz, 97))

    # A length-13 cycle, a transient branch, a reflection and a reset.
    length = 13
    initial = tuple(i * i - 8 for i in range(16))
    rows = []
    for i in range(length):
        row = [0] * 16
        row[(i + 1) % length] = 1
        rows.append(tuple(row + [i - 5]))
    rows.append((0,) * 4 + (-2,) + (0,) * 11 + (1,))
    rows.append((0,) * 14 + (-1, 0, 1))
    rows.append((0,) * 16 + (42,))

    def shifted(i, n):
        turns, rem = divmod(n, length)
        offsets = sum((i + j) % length - 5 for j in range(rem))
        return initial[(i + rem) % length] + 13 * turns + offsets

    ticks = 10**15 - 81
    expected = tuple(shifted(i, ticks) for i in range(length))
    expected += (1 - 2 * shifted(4, ticks - 1), 1 - initial[14], 42)
    check(initial, (tuple(rows),), ticks, expected)

    # The binomial theorem shifts the powers of x to the powers of x + 1.
    degree = 9
    ticks = 1234567890123
    pascal = tuple(tuple(comb(i, j) for j in range(degree + 1)) + (0,)
                   for i in range(degree + 1))
    start = tuple((-2)**i for i in range(degree + 1))
    expected = tuple((ticks - 2)**i for i in range(degree + 1))
    check(start, (pascal,), ticks, expected)

    # A sign reversal obscures linear drift until two steps are combined.
    ticks = 10**15 - 1
    alternating = ((-1, 0, 0), (1, -1, 0))
    check((6, 5), (alternating,), ticks, (-6, 6 * ticks - 5))

    # A rotation of order three and a quadratic counter coexist. Repeated
    # squaring alone cannot turn this rotation into the identity.
    ticks = 10**15
    mixed = ((0, -1, 0, 0, 0), (1, -1, 0, 0, 0),
             (0, 0, 1, 0, 1), (0, 0, 1, 1, 0))
    assert ticks % 3 == 1
    check((4, -2, 7, 10), (mixed,), ticks,
          (2, 6, ticks + 7, 10 + 7 * ticks + comb(ticks, 2)))

    check((-11,), (((-1, 3),), ((-1, 6),)), 10**15, (-11 + 3 * (10**15 // 2),))


if __name__ == "__main__":
    random_schedules()
    boundaries()
    long_runs()
    print("480 seeded schedules, boundary checks and six analytic long runs passed.")
