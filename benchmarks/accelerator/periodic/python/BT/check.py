"""Independent simultaneous simulation and long closed-form checks."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import advance


def simulate(state, schedule, ticks):
    d = len(state)
    for t in range(ticks):
        next_state = []
        for row in schedule[t % len(schedule)]:
            value = row[d]
            for j in range(d):
                value += row[j] * state[j]
            next_state.append(value)
        state = tuple(next_state)
    return state


def verify(state, schedule, ticks, expected=None):
    if expected is None:
        assert ticks <= 200
        expected = simulate(state, schedule, ticks)
    actual = advance(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, schedule, ticks, actual, expected)


def random_step(rng, d, kind, order):
    permutation = rng.sample(range(d), d)
    sign = rng.choice((-1, 1))
    # A dense perturbation in the all-ones direction annihilates that
    # direction. Signed permutations with a common sign preserve its span.
    common = [rng.choice((-2, -1, 1, 2)) for _ in range(d - 1)]
    common.append(-sum(common))
    rows = []
    for i in range(d):
        row = [0] * d
        if kind == "permutation":
            row[permutation[i]] = rng.choice((-1, 1))
        elif kind == "copy":
            row[rng.randrange(d)] = rng.choice((-1, 0, 1, 1))
        elif kind == "triangular":
            row[i] = rng.choice((-1, 0, 1, 1))
            for j in range(d):
                if order[j] < order[i] and rng.randrange(2):
                    row[j] = rng.choice((-3, -1, 1, 2))
        elif kind == "dense":
            row = common.copy()
            row[permutation[i]] += sign
        elif kind == "arbitrary":
            row = [rng.randint(-3, 3) for _ in range(d)]
        else:
            assert kind == "reset"
        rows.append((*row, rng.randint(-20, 20)))
    return tuple(rows)


def random_cases():
    rng = Random(43017)
    kinds = ("permutation", "copy", "triangular", "dense", "reset", "mixed")
    for case in range(540):
        kind = kinds[case % len(kinds)]
        d = rng.randint(1, 7)
        p = rng.randint(1, 6)
        order = rng.sample(range(d), d)
        state = tuple(rng.randint(-50, 50) for _ in range(d))
        if kind == "reset":
            plan = [rng.choice(("copy", "arbitrary", "triangular")) for _ in range(p)]
            plan[rng.randrange(p)] = "reset"
        elif kind == "mixed":
            plan = [rng.choice(("permutation", "copy", "dense", "triangular"))
                    for _ in range(p)]
            # Preserve a bounded period map by zeroing one step or by
            # composing only maps preserving the all-ones direction.
            if rng.randrange(2):
                plan[rng.randrange(p)] = "reset"
            else:
                plan = [rng.choice(("dense", "rotate")) for _ in range(p)]
        else:
            plan = [kind] * p
        schedule = []
        for step_kind in plan:
            if step_kind == "rotate":
                shift = rng.randrange(d)
                step = tuple(tuple(int(j == (i + shift) % d) for j in range(d))
                             + (rng.randint(-10, 10),) for i in range(d))
            else:
                step = random_step(rng, d, step_kind, order)
            schedule.append(step)
        schedule = tuple(schedule)
        verify(state, schedule, rng.randint(3, 23) * p + rng.randrange(p))
        verify(state, schedule, rng.randint(0, 2) * p + rng.randrange(p))
        if case % 11 == 0:
            verify(state, schedule, 0)


def boundaries():
    # Chains into resets, a signed cycle and a partial period.
    state = (7, -9, 3, 5, -8)
    step = ((0, 3, 0, 0, 0, 4), (0, 0, -2, 0, 0, -3),
            (0, 0, 0, 0, 0, 2), (0, 0, 0, 0, -1, 1),
            (0, 0, 0, 1, 0, 3))
    other = ((0, 1, 2, 0, 0, 0), (0, 0, 0, 1, 0, 3),
             (0, 0, 0, 0, 1, -2), (0, 0, 0, 1, 0, 4),
             (0, 0, 0, 0, 1, 5))
    for ticks in range(31):
        verify(state, (step,), ticks)
        verify(state, (step, other), ticks)
        verify((-1000000,), (((-1, 1000000),), ((1, -7),)), ticks)
    # General integer scales within a short horizon.
    verify((4,), (((-3, -8),),), 43)
    verify((1, -3, 9), (((0, -2, 0, 1), (0, 0, 3, -2), (1, 0, 0, 7)),), 49)

    # Squaring a mixed step can recover single-source rows.
    verify((1, 2), (((1, 1, 0), (1, -1, 0)),), 79)

    # The last reset overwrites the two earlier dense calculations.
    dense = ((1, 2, -3), (9, -4, 7))
    reset = ((0, 0, -1), (0, 0, 8))
    for t in range(17):
        verify((0, 2), (dense, dense, reset), t)


def long_cases():
    n = 10**15
    # A growing cubic and a reset that leaves a linear drift.
    cubic = ((1, 1, 0, 0), (0, 1, 1, 0), (0, 0, 1, 1))
    verify((2, -3, 4), (cubic,), n,
           (2 - 3*n + 4*comb(n, 2) + comb(n, 3), -3 + 4*n + comb(n, 2), 4 + n))
    transient = ((1, 1, 0, 0), (0, 1, 1, 0), (0, 0, 0, 0))
    verify((3, 4, 8), (transient,), n, (3 + 4*n + 8*(n-1), 12, 0))

    # The signed swap gains two units per two ticks. Field four resets.
    swap = ((0, 1, 0, 0, 0, 3), (1, 0, 0, 0, 0, -1),
            (0, 0, -1, 0, 0, 5), (0, 0, 0, 0, 0, 7),
            (0, 0, 0, 2, 0, 1))
    half = (n - 1) // 2
    verify((3, 4, 8, -2, 9), (swap,), n-1,
           (4 + 2*half + 3, 3 + 2*half - 1, -3, 7, 15))

    # Two noncommuting steps translate by (5, -1), then one extra swap.
    pair = (((0, 1, 0), (1, 0, 2)), ((0, 1, 3), (1, 0, -1)))
    verify((7, -2), pair, n-1, (-2 - half, 7 + 5*half + 2))
    # The mixed recurrence returns to its start after three applications.
    rotation = ((0, 1, 0), (-1, -1, 0))
    verify((7, -2), (rotation,), n, (-2, -5))

    # A period-three increment on the first two axes and a drifting third.
    drift = ((0, 1, 0, 0), (-1, -1, 0, 0), (0, 0, 1, 7))
    verify((7, -2, -5), (drift,), n - 2, (-5, 7, -5 + 7 * (n - 2)))
    # Order six exceeds the two-dimensional probe and keeps both powers mixed.
    six = ((1, 1, 0), (-1, 0, 0))
    verify((7, -2), (six,), n, (-5, 7))

    # Every period cancels a shear and leaves two translations.
    shear = (((1, 1, 0), (0, 1, 0)), ((1, -1, 1), (0, 1, -1)))
    verify((6, 2), shear, n, (6 + n//2, 2 - n//2))

    # Full dimension, one cycle with 16 simultaneous assignments.
    start = tuple(range(16))
    rotate = tuple(tuple(int(j == (i+1) % 16) for j in range(16)) + (1,)
                   for i in range(16))
    verify(start, (rotate,), n-1, tuple(x + n-1 for x in start[-1:] + start[:-1]))
    # Full dimension and period. Pascal's identity gives each counter.
    shift = tuple(tuple(int(j in (i, i+1)) for j in range(16)) + (int(i == 15),)
                  for i in range(16))
    verify((0,) * 16, (shift,) * 16, n, tuple(comb(n, 16-i) for i in range(16)))


if __name__ == "__main__":
    random_cases()
    boundaries()
    long_cases()
    print("Passed 540 random schedules, boundary cases and ten analytical long runs.")
