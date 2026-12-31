"""Check the transfer sequence, conservation of mass and a literal replay."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _cycle, direct, generate


def literal(state, schedule, ticks):
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        previous = state
        state = tuple(
            row[-1] + sum(row[j] * previous[j] for j in range(len(previous)))
            for row in step
        )
        assert sum(state[:5]) == sum(previous[:5]) + sum(row[-1] for row in step[:5])
        assert state[6] == previous[6] + previous[0] + previous[1]
        assert min(state[:5]) >= 0
    return state


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 7
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def hand_check():
    schedule = _cycle(10, 3, 4, 2, 1, 2, 3)
    # The first load has 16 light and 7 dark grams. The second has 16 and 6.
    trajectory = (
        (2, 1, 12, 4, 8, -2, 5),
        (12, 4, 12, 4, 8, -2, 8),
        (16, 6, 0, 16, 8, -2, 24),
        (0, 7, 16, 0, 24, -2, 46),
        (2, 0, 23, 0, 24, 3, 53),
        (12, 3, 23, 0, 24, 3, 55),
        (16, 5, 0, 23, 24, 3, 70),
        (0, 6, 16, 0, 47, 3, 91),
        (2, 0, 22, 0, 47, 5, 97),
    )
    for ticks, answer in enumerate(trajectory):
        assert literal(trajectory[0], schedule, ticks) == answer
        assert direct(trajectory[0], schedule, ticks) == answer


def main():
    hand_check()
    rng = Random(26035)
    for i in range(240):
        seed = rng.randint(-10**12, 10**12)
        ticks = 4 * rng.randrange(13) + i % 4
        job = generate(seed, ticks)
        validate(job)
        assert job == generate(seed, ticks)
        assert job[-1] == ticks
        assert job[:2] == generate(seed, 0)[:2]
        expected = literal(*job)
        actual = direct(*job)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (seed, ticks, actual, expected)

    # Check repeating stock and constant increments at every phase.
    for seed in (0, -9, 178, -(1 << 130), (1 << 170) + 23):
        state, schedule, _ = generate(seed, 1)
        for phase in range(4):
            a = literal(state, schedule, 8 + phase)
            b = literal(state, schedule, 12 + phase)
            c = literal(state, schedule, 16 + phase)
            assert a[:4] == b[:4] == c[:4]
            assert b[4] > a[4] and b[6] > a[6]
            assert all(c[k] - b[k] == b[k] - a[k] for k in (4, 5, 6))

        # Never run the literal loop over the maximum horizon.
        job = generate(seed, 10**15)
        validate(job)
        assert job == (state, schedule, 10**15)


if __name__ == "__main__":
    main()
