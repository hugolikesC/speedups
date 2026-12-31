"""Compare the scoreboard replay with simultaneous matrix updates."""

from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for step in islice(cycle(schedule), ticks):
        state = tuple(
            row[-1] + sum(c * v for c, v in zip(row[:-1], state))
            for row in step
        )
    return state


def check_hand_score():
    state = (22, 19, 2)
    schedule = (
        ((1, 0, 0, 5), (0, 1, 0, 5), (0, 0, 1, 2)),
        ((1, 0, 1, 7), (0, 1, 0, 6), (0, 0, 0, 2)),
        ((1, 0, 0, 4), (0, 1, 1, 6), (0, 0, 0, 2)),
        ((1, 0, 1, 9), (0, 1, 0, 7), (0, 0, 0, 4)),
        ((1, 0, 0, 6), (0, 1, 0, 6), (0, 0, 1, 2)),
    )
    # Heats five and six tie across the repeat. Heat seven pays eight.
    expected = (
        (22, 19, 2), (27, 24, 4), (38, 30, 2), (42, 38, 2),
        (53, 45, 4), (59, 51, 6), (64, 56, 8), (79, 62, 2),
    )
    for ticks, score in enumerate(expected):
        assert direct(state, schedule, ticks) == score
        assert generic(state, schedule, ticks) == score
    assert generic(state, schedule[::-1], 5) != expected[5]


def check_sample(seed, ticks):
    sample = generate(seed, ticks)
    assert type(sample) is tuple and len(sample) == 3
    state, schedule, horizon = sample
    assert type(horizon) is int and horizon == ticks
    assert sample == generate(seed, ticks)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    assert type(state) is tuple and len(state) == 3
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 5
    for i, step in enumerate(schedule, 1):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
        red, blue, bonus = step
        assert (red[3] == blue[3]) == (i in (1, 5))
        assert bonus[3] == state[2] * (2 if i == 4 else 1)
        assert all(sum(row[j] for row in step) == 1 for j in range(3))
        assert sum(row[3] for row in step) <= 26

    actual = direct(*sample)
    assert type(actual) is tuple and len(actual) == 3
    assert all(type(x) is int for x in actual)
    assert actual == generic(*sample), (seed, ticks, actual)


def main():
    check_hand_score()
    rng = Random(6007)
    for ticks in range(16):
        check_sample(-71, ticks)
    for _ in range(240):
        check_sample(rng.randint(-1_000_000, 1_000_000), rng.randrange(81))
    print("Matched the hand ledger, 16 boundary cases and 240 random schedules.")


if __name__ == "__main__":
    main()
