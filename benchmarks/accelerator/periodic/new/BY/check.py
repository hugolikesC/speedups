"""Check deterministic levels, score order and simultaneous updates."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * x for j, x in enumerate(state))
                      for row in step)
    return state


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(state) is tuple and len(state) == 6
    assert type(schedule) is tuple and len(schedule) == 5
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

        # Each strength comes from a different opening position plus a bonus.
        assert all(sorted(row[:-1]) == [0, 0, 0, 0, 0, 1] for row in step[:5])
        assert sorted(row.index(1) for row in step[:5]) == list(range(5))
        assert all(0 <= row[-1] <= 6 for row in step[:5])
        score = step[5]
        assert sum(map(abs, score[:5])) <= 4 and score[5] == 1
        assert -16 <= score[-1] <= 0

    # After t encounters a strength grows by at most 6t. Sum the maximum
    # absolute contribution from the five original strengths and all bonuses.
    horizon = 10**15
    bound = (1 + 4 * horizon) * 1_000_000 + 16 * horizon + 12 * horizon * (horizon - 1)
    assert bound.bit_length() < 4096


def hand_check():
    state, schedule, _ = generate(5, 0)
    # Opening strengths score -10, +13, -16, 0 and +11. The first
    # gate of the next lap scores -5 with the rotated party.
    expected = (
        (12, 21, 17, 40, 32, 0),
        (21, 17, 15, 32, 42, -10),
        (17, 15, 23, 42, 36, 3),
        (15, 23, 20, 36, 46, -13),
        (23, 20, 18, 46, 40, -13),
        (20, 18, 26, 40, 52, -2),
        (18, 26, 23, 52, 42, -7),
    )
    for ticks, result in enumerate(expected):
        assert simulate(state, schedule, ticks) == result
        assert direct(state, schedule, ticks) == result
    assert simulate(state, schedule[::-1], 5) != expected[5]


def check(seed, ticks):
    job = generate(seed, ticks)
    validate(job)
    state, schedule, n = job
    assert ticks == n and generate(seed, ticks) == job
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    result = direct(*job)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == simulate(*job), (seed, ticks, result)
    assert sum(result[:3]) == sum(state[:3]) + sum(schedule[t % 5][2][6] for t in range(n))
    assert sum(result[3:5]) == sum(state[3:5]) + sum(schedule[t % 5][4][6] for t in range(n))


if __name__ == "__main__":
    hand_check()
    rng = random.Random(32009)
    for _ in range(240):
        check(rng.randint(-(2**95), 2**95), rng.randrange(76))
    for seed in (0, -1, 1, 2**128 + 3):
        for ticks in (0, 1, 4, 5, 6, 29, 30, 31):
            check(seed, ticks)
    print("Passed 240 random runs, 32 boundary runs and a hand-checked lap transition.")
