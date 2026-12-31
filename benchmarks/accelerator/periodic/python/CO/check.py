"""Compare exact jumps to simultaneous updates and independent closed forms."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    """Read only the old state until all fields of a step are complete."""
    assert ticks <= 300
    cursor = 0
    for _ in range(ticks):
        next_state = []
        for row in schedule[cursor]:
            value = row[-1]
            for j, field in enumerate(state):
                value += field * row[j]
            next_state.append(value)
        state = tuple(next_state)
        cursor += 1
        if cursor == len(schedule):
            cursor = 0
    return state


def check(state, schedule, ticks, expected=None):
    d = len(state)
    assert type(state) is tuple and 1 <= d <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    if expected is None:
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and len(actual) == d
    assert all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def random_schedule(rng, kind):
    d = rng.randint(1, 10)
    period = rng.randint(1, 6)

    def bias():
        return rng.randint(-17, 17)

    def permutation():
        order = list(range(d))
        rng.shuffle(order)
        result = []
        for source in order:
            weights = [0] * d
            weights[source] = rng.choice((-1, 1))
            result.append((*weights, bias()))
        return tuple(result)

    if kind == "dense reset":
        # A complete reset bounds every product regardless of intervening rows.
        reset = rng.randrange(period)
        schedule = []
        for t in range(period):
            schedule.append(tuple(
                tuple(0 if t == reset else rng.randint(-3, 3) for _ in range(d)) + (bias(),)
                for _ in range(d)
            ))
        return tuple(schedule)

    if kind == "permutation":
        return tuple(permutation() for _ in range(period))

    if kind == "copy":
        steps = []
        for _ in range(period):
            rows = []
            for _ in range(d):
                weights = [0] * d
                weights[rng.randrange(d)] = rng.choice((-1, 0, 1, 1))
                rows.append((*weights, bias()))
            steps.append(tuple(rows))
        return tuple(steps)

    if kind in ("upper", "lower"):
        # The diagonal has magnitude at most one. Dependencies off the
        # diagonal go in a fixed direction, giving at most polynomial growth.
        schedule = []
        for _ in range(period):
            rows = []
            for i in range(d):
                row = [0] * d
                row[i] = rng.choice((-1, 0, 1, 1))
                positions = range(i + 1, d) if kind == "upper" else range(i)
                for j in positions:
                    row[j] = rng.randint(-2, 2)
                rows.append((*row, bias()))
            schedule.append(tuple(rows))
        return tuple(schedule)

    # Dense I + k*u*v^T with v^T u = 0. Changing the sign of k inverts
    # its linear part, so sandwiching a permutation also has bounded powers.
    d = 2 * rng.randint(1, 7)
    u = tuple(rng.choice((-1, 1)) for _ in range(d))
    v = tuple(x if i < d // 2 else -x for i, x in enumerate(u))
    assert sum(x * y for x, y in zip(u, v)) == 0

    def shear(k):
        return tuple(
            tuple(int(i == j) + k * u[i] * v[j] for j in range(d)) + (bias(),)
            for i in range(d)
        )

    if kind == "conjugate":
        return shear(2), permutation(), shear(-2)
    assert kind == "shear"
    return tuple(shear(rng.choice((-3, -1, 1, 2))) for _ in range(period))


def random_checks():
    rng = Random(9407)
    count = 0
    for kind in ("dense reset", "permutation", "copy", "upper", "lower", "conjugate", "shear"):
        for _ in range(64):
            schedule = random_schedule(rng, kind)
            state = tuple(rng.randint(-50, 50) for _ in schedule[0])
            period = len(schedule)
            ticks = rng.randrange(30) * period + rng.randrange(period)
            check(state, schedule, ticks)
            check(state, schedule, 0)
            check(state, schedule, period - 1)
            count += 1
    return count


def chain(d):
    # Each field accumulates the previous field, starting with a unit input.
    return tuple(
        tuple(int(j == i or j == i - 1) for j in range(d)) + (int(i == 0),)
        for i in range(d)
    )


def conveyor(width):
    # Rotate the first width counters, incrementing one, and clear the others.
    order = list(range(1, width)) + [0]
    return tuple(
        tuple(int(i < width and order[i] == j) for j in range(16)) + (int(i == width - 1),)
        for i in range(16)
    )


def boundary_checks():
    for d in (1, 2, 5, 8, 16):
        step = chain(d)
        for ticks in (0, 1, 2, 7, 8, 9, 10, 11, 12, 23, 64):
            check((0,) * d, (step,), ticks)
    # Alternating order changes both the constant offset and partial replay.
    a = ((0, 1, 4), (1, 0, -3))
    b = ((-1, 0, 8), (0, -1, 5))
    for schedule in ((a, b), (b, a), (a, b) * 8):
        for ticks in (0, 1, 2, 3, 8, 15, 16, 17, 143, 281):
            check((-1000000, 1000000), schedule, ticks)
    # The first eight differences have sparse support and later move elsewhere.
    for width in (9, 11, 16):
        for ticks in (9, 10, 11, 15, 16, 17, 33, 74, 125, 240):
            check((0,) * 16, (conveyor(width),), ticks)


def large_checks():
    horizon = 10**15
    for d in (4, 16):
        check((0,) * d, (chain(d),), horizon,
              tuple(comb(horizon, i + 1) for i in range(d)))

    # A pair of swaps translates both counters by two.
    swap = ((0, 1, 3), (1, 0, -1))
    pairs = 400000000000000
    check((5, -8), (swap,), 2 * pairs + 1, (2 * pairs - 5, 2 * pairs + 4))

    # One complete period adds two to x, subtracts three from y and resets z.
    first = ((0, 1, 0, 2), (1, 0, 0, -1), (0, 0, 0, 0))
    second = ((0, 1, 0, 3), (1, 0, 0, -5), (0, 0, 0, 7))
    check((5, -7, 9), (first, second), 2 * pairs + 1,
          (-7 - 3 * pairs + 2, 5 + 2 * pairs - 1, 0))

    # After every complete rotation, each live counter has increased by one.
    cycles = 60000000000000
    for width in (11, 16):
        initial = (0,) * width + (42,) * (16 - width)
        expected = (cycles,) * (width - 4) + (cycles + 1,) * 4 + (0,) * (16 - width)
        check(initial, (conveyor(width),), width * cycles + 4, expected)

    # A chain of resets becomes stationary only after the probe window.
    shift = tuple(tuple(int(i == j + 1) for j in range(16)) + (0,) for i in range(16))
    check(tuple(range(1, 17)), (shift,), horizon, (0,) * 16)

    # Squaring this sign-changing shear gives a translation along x for fixed y.
    reflected = ((-1, 1, 0), (0, -1, 0))
    check((3, 5), (reflected,), horizon, (3 - 5 * horizon, 5))

    # A fixed complete period can still have a nontrivial partial period.
    flip = ((0, 1, 2), (1, 0, -2))
    check((4, 8), (flip, flip), horizon - 1, (10, 2))
    check((4, 8), (flip,), horizon, (4, 8))
    check((4, 8), (((1, 0, 3), (0, 1, -7)),), horizon,
          (4 + 3 * horizon, 8 - 7 * horizon))

    # An initial reset precedes a constant second difference in z.
    settle = ((0, 0, 0, 0), (1, 1, 0, 1), (0, 1, 1, 0))
    check((5, 0, 0), (settle,), horizon,
          (0, horizon + 5, comb(horizon, 2) + 5 * (horizon - 1)))

    # The first increment clears a fourth field. Only later do increments
    # repeat every three blocks, with a drift of three per active counter.
    rotate = ((0, 1, 0, 0, 0), (0, 0, 1, 0, 0),
              (1, 0, 0, 0, 3), (0, 0, 0, 0, 0))
    drift = 900000000000000
    check((2, -4, 7, 5), (rotate,), drift + 2, (drift + 7, drift + 5, drift - 1, 0))


if __name__ == "__main__":
    jobs = random_checks()
    boundary_checks()
    large_checks()
    print("Passed", jobs, "random schedules, boundary cases and 13 large hand calculations.")
