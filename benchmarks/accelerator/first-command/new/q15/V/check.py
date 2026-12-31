"""Small exact comparisons for the ticket printer schedule."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and 3 <= len(state) <= 10
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 10
    d = len(state)
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
            assert all(v in (0, 1) for v in row[:-1])
        # Each previous field goes to exactly one destination. No product
        # of these matrices can duplicate a field or amplify its magnitude.
        assert all(sum(row[j] for row in step) == 1 for j in range(d))
    max_shift = max(sum(abs(row[-1]) for row in step) for step in schedule)
    assert (sum(state) + 10**15 * max_shift).bit_length() <= 4096


def generic(state, schedule, ticks):
    for index in range(ticks):
        step = schedule[index % len(schedule)]
        vector = state + (1,)
        updated = tuple(sum(a * b for a, b in zip(row, vector)) for row in step)
        assert min(updated) >= 0
        assert sum(updated) == sum(state) + step[1][-1]
        state = updated
    return state


def hand_example():
    state = (11, 30, 8, 20, 1)
    sell = (
        (1, 0, 0, 0, 0, -7),
        (0, 1, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 7),
        (0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 1, 0),
    )
    reload = (
        (0, 1, 0, 0, 0, -14),
        (0, 0, 0, 0, 0, 40),
        (0, 0, 0, 0, 0, 12),
        (0, 0, 1, 1, 0, 0),
        (1, 0, 0, 0, 1, 2),
    )
    # Sell seven, retire four unused blanks and settle fifteen sales.
    # Two test prints and twelve sales leave sixteen on the loaded roll.
    expected = (
        state, (4, 30, 15, 20, 1), (16, 40, 12, 35, 7),
        (9, 40, 19, 35, 7), (26, 40, 12, 54, 18),
    )
    for ticks, answer in enumerate(expected):
        job = state, (sell, reload), ticks
        validate(job)
        assert direct(*job) == generic(*job) == answer
    reversed_job = state, (reload, sell), 2
    assert direct(*reversed_job) == generic(*reversed_job) == (9, 40, 19, 28, 14)


def compare(seed, ticks):
    job = generate(seed, ticks)
    validate(job)
    assert job[2] == ticks and job == generate(seed, ticks)
    huge = generate(seed, 10**15)
    validate(huge)
    assert huge[:2] == job[:2] and huge[2] == 10**15
    observed = direct(*job)
    assert type(observed) is tuple and all(type(v) is int for v in observed)
    assert observed == generic(*job), (seed, ticks, observed)
    assert job == generate(seed, ticks)


def main():
    hand_example()
    for seed in (0, -1, 1, 10**80 + 37):
        for ticks in range(16):
            compare(seed, ticks)
        state, schedule, _ = generate(seed, 0)
        period = len(schedule)
        first, second, third = (direct(state, schedule, i * period) for i in (1, 2, 3))
        assert first[:3] == second[:3] == third[:3]
        for j in (3, 4):
            assert third[j] - second[j] == second[j] - first[j] > 0
    assert generate(1, 0)[:2] != generate(2, 0)[:2]
    rng = Random(518273)
    for _ in range(240):
        compare(rng.randrange(-10**25, 10**25), rng.randrange(81))
    print("Passed 240 randomized cases, 64 boundary cases and hand checks")


if __name__ == "__main__":
    main()
