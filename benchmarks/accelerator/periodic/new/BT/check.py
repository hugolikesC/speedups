"""Compare row commands with simultaneous updates and geometric positions."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        old = state
        state = tuple(row[-1] + sum(c * x for c, x in zip(row, old))
                      for row in schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def shape(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 4
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(schedule) is tuple and len(schedule) in (4, 6, 8, 10)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def geometry(state, schedule):
    # Reconstruct each centre directly from the symmetric outline.
    left, right, y0, total = state
    rise = 2 * y0
    half = schedule[0][3][-1] - rise
    period = len(schedule)
    assert half > 0 and (right - left) > period * half
    first, last = left, right
    for t in range(1, period + 1):
        inset = half * min(t, period - t)
        start, finish = left + inset, right - inset
        if t & 1:
            start, finish = finish, start
        total += abs(last - first) + rise + abs(start - last)
        first, last = start, finish
        assert direct(state, schedule, t) == (first, last, y0 + t * rise, total)
    # Successive insets in half-pitches sum to the square of the flank length.
    distance = period * (right - left + rise + half) - 2 * half * (period // 2) ** 2
    assert total == state[3] + distance
    assert generic(state, schedule, period) == (left, right, y0 + period * rise, total)


def check_job(seed, ticks):
    job = generate(seed, ticks)
    shape(job)
    state, schedule, actual_ticks = job
    assert ticks == actual_ticks and job == generate(seed, ticks)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    actual = direct(*job)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == generic(*job), (seed, ticks)
    geometry(state, schedule)
    split = ticks // 2
    phase = split % len(schedule)
    remaining = schedule[phase:] + schedule[:phase]
    assert direct(direct(state, schedule, split), remaining, ticks - split) == actual
    return len(schedule)


def main():
    # Ten tiles on 50 mm centres give a 450 mm centre span.
    # The four runs span 450, 400, 350 and 400 mm plus a 75 mm transfer each.
    trace = (
        (-225, 225, 25, 0),
        (200, -200, 75, 525),
        (-175, 175, 125, 1000),
        (200, -200, 175, 1425),
        (-225, 225, 225, 1900),
        (200, -200, 275, 2425),
    )
    for ticks, expected in enumerate(trace):
        job = generate(0, ticks)
        assert direct(*job) == generic(*job) == expected
    periods = {check_job(seed, 0) for seed in range(8)}
    assert periods == {4, 6, 8, 10}
    for seed in (-1, -(2**180), 2**180 + 3, 2047):
        check_job(seed, 31)
    rng = Random(89153)
    for _ in range(240):
        check_job(rng.randint(-10**12, 10**12), rng.randrange(61))
    print("Hand trace, row geometry, period boundaries and 240 random jobs passed.")


if __name__ == "__main__":
    main()
