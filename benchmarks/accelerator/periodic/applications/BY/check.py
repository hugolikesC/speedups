"""Check shift order, exact simultaneous updates and carton balances."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(row[-1] + sum(a * b for a, b in zip(row, state))
                      for row in step)
    return state


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(state) is tuple and len(state) == 6
    assert type(schedule) is tuple and len(schedule) == 3
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def hand_example():
    # A delivery of 21 covers three issues of 7, 6 and 8. Broken counts
    # are 2, 1 and 2. One more loss is pending at the opening count.
    _, template, _ = generate(0, 0)
    offsets = ((14, 7, 23, -2, 0, 0),
               (-6, 6, 1, -1, 0, 0),
               (-8, 8, 0, -2, 0, 2))
    shifts = tuple(tuple(row[:-1] + (k,) for row, k in zip(step, changes))
                   for step, changes in zip(template, offsets))
    expected = (
        (10, 8, 19, 6, 40, 2),
        (24, 7, 34, 12, 40, 2),
        (18, 6, 28, 6, 52, 2),
        (10, 8, 18, 10, 52, 8),
        (24, 7, 33, 16, 52, 8),
        (18, 6, 27, 6, 68, 8),
        (10, 8, 18, 10, 68, 13),
    )
    for ticks, result in enumerate(expected):
        assert generic(expected[0], shifts, ticks) == result
        assert direct(expected[0], shifts, ticks) == result
    assert generic(expected[0], shifts[::-1], 3) != expected[3]


def check_job(seed, ticks):
    job = generate(seed, ticks)
    validate(job)
    state, schedule, length = job
    assert length == ticks and generate(seed, ticks) == job
    distant = generate(seed, 10**15)
    validate(distant)
    assert distant == (state, schedule, 10**15)
    result = direct(*job)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == generic(*job), (seed, ticks, result)
    rack, staged, ledger, dock, shipped, losses = result
    assert min(result) >= 0 and ledger >= rack + staged
    receipt = sum(schedule[0][i][-1] for i in (0, 1))
    assert ledger + dock + shipped + losses == sum(state[2:]) + receipt * ((ticks + 2) // 3)
    if ticks and ticks % 3 == 0:
        assert ledger == rack + staged and rack == state[0]


def check_growth():
    # Equality of affine maps on the origin and basis vectors implies
    # equality everywhere. After one day each further day adds a fixed pair
    # of totals, leaving all four operating balances unchanged.
    _, schedule, _ = generate(-103, 0)
    reference = None
    for j in range(-1, 6):
        state = tuple(int(i == j) for i in range(6))
        day = generic(state, schedule, 3)
        later = generic(day, schedule, 3)
        change = tuple(b - a for a, b in zip(day, later))
        if reference is None:
            reference = change
        assert change == reference and change[:4] == (0, 0, 0, 0)
        assert change[4] > 0 and change[5] > 0


if __name__ == "__main__":
    hand_example()
    check_growth()
    rng = random.Random(2986)
    for _ in range(240):
        check_job(rng.randint(-(2**80), 2**80), rng.randrange(49))
    for seed in (0, 1, -1, 2**180 + 23):
        for ticks in range(7):
            check_job(seed, ticks)
    print("Passed 240 random jobs, 28 boundary jobs, two hand-checked days and growth checks.")
