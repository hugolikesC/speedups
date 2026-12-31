"""Check the moth's six state fields against simultaneous affine updates."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import _step, direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 128
    for frame in range(ticks):
        step = schedule[frame % len(schedule)]
        state = tuple(
            row[-1] + sum(row[j] * state[j] for j in range(len(state)))
            for row in step
        )
    return state


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, count = job
    assert type(count) is int and count == ticks
    assert type(state) is tuple and len(state) == 6
    assert all(type(v) is int and abs(v) <= 1000000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 8
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert sum(s[2][-1] for s in schedule) == 0
    assert sum(s[3][-1] for s in schedule) == 0


def by_hand():
    state = (512, 768, 19, 0, 0, 0)
    kicks = ((-1, 6), (-2, 3), (-2, -3), (-1, -6),
             (1, -6), (2, -3), (2, 3), (1, 6))
    schedule = tuple(_step(ax, ay) for ax, ay in kicks)
    # The first two endpoints are (530, 774) and (546, 783).
    answers = {
        0: state,
        1: (530, 774, 18, 6, 530, 774),
        2: (546, 783, 16, 9, 1076, 1557),
        8: (640, 768, 19, 0, 4660, 6228),
        9: (658, 774, 18, 6, 5318, 7002),
    }
    for ticks, expected in answers.items():
        assert direct(state, schedule, ticks) == expected
        assert generic(state, schedule, ticks) == expected


def main():
    by_hand()
    rng = Random(310874)
    tails = set()
    for case in range(256):
        seed = rng.randint(-10**12, 10**12)
        ticks = rng.randrange(97)
        if case < 16:
            ticks = case
        job = generate(seed, ticks)
        validate(job, ticks)
        assert job == generate(seed, ticks)
        state, schedule, count = job
        tails.add(count % len(schedule))
        expected = generic(*job)
        actual = direct(*job)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (seed, ticks, expected, actual)

        # A whole wingbeat restores vertical position and both velocities.
        once = generic(state, schedule, 8)
        assert once[1:4] == state[1:4]
        assert 8 * 16 <= abs(once[0] - state[0]) <= 8 * 31
        # Continuing at the exact phase must retain earlier trail samples.
        cut = rng.randrange(ticks + 1)
        phase = cut % len(schedule)
        rotated = schedule[phase:] + schedule[:phase]
        continued = direct(direct(state, schedule, cut), rotated, ticks - cut)
        assert continued == expected
    assert tails == set(range(8))

    for seed in (0, -1, 1, -(2 ** 140 + 3), 2 ** 160 + 7):
        short = generate(seed, 1)
        long = generate(seed, 10 ** 15)
        validate(long, 10 ** 15)
        assert long[:2] == short[:2] == generate(seed, 0)[:2]


if __name__ == "__main__":
    main()
