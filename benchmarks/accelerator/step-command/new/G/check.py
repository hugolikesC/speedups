"""Independent row evaluation and fleet conservation checks."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def apply(state, step):
    return tuple(
        row[-1] + sum(row[j] * v for j, v in enumerate(state))
        for row in step
    )


def generic(state, schedule, ticks):
    index = 0
    for _ in range(ticks):
        state = apply(state, schedule[index])
        index += 1
        if index == len(schedule):
            index = 0
    return state


def validate(state, schedule):
    assert type(state) is tuple and len(state) == 4
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 4
    current = state
    targets = (
        (range(4, 8), range(4, 8), 6, 4),
        (range(-4, 0), range(14, 18), 5, 10),
        (range(2, 4), range(2, 4), 7, 3),
        ((0,), (0,), 4, 1),
    )
    for step, (rail_band, lake_band, rail_rate, lake_rate) in zip(schedule, targets):
        assert type(step) is tuple and len(step) == 4
        for row in step:
            assert type(row) is tuple and len(row) == 5
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        before = current[3]
        current = apply(current, step)
        rail, lake, stored, checks = current
        assert min(rail, lake, stored) >= 0
        assert rail + lake + stored == sum(state[:3])
        assert rail - state[0] in rail_band and lake - state[1] in lake_band
        assert checks - before == rail_rate * rail + lake_rate * lake + stored
    assert current[:3] == state[:3]


def hand_example():
    state = (24, 6, 20, 10)
    schedule = (
        ((1, 0, 0, 0, 4), (0, 1, 0, 0, 5), (0, 0, 1, 0, -9), (6, 4, 1, 1, 35)),
        ((1, 0, 0, 0, -6), (0, 1, 0, 0, 9), (0, 0, 1, 0, -3), (5, 10, 1, 1, 57)),
        ((1, 0, 0, 0, 4), (0, 1, 0, 0, -11), (0, 0, 1, 0, 7), (7, 3, 1, 1, 2)),
        ((1, 0, 0, 0, -2), (0, 1, 0, 0, -3), (0, 0, 1, 0, 5), (4, 1, 1, 1, -6)),
    )
    # The four seasons require 223, 318, 224 and 122 inspections.
    expected = (
        state, (28, 11, 11, 233), (22, 20, 8, 551),
        (26, 9, 15, 775), (24, 6, 20, 897), (28, 11, 11, 1120),
    )
    validate(state, schedule)
    for ticks, wanted in enumerate(expected):
        assert generic(state, schedule, ticks) == wanted
        assert direct(state, schedule, ticks) == wanted


def main():
    hand_example()
    rng = Random(60817)
    for index in range(256):
        seed = rng.getrandbits(64) - 2**63
        ticks = index if index < 9 else rng.getrandbits(6)
        data = generate(seed, ticks)
        assert type(data) is tuple and data == generate(seed, ticks)
        state, steps, count = data
        assert type(count) is int and count == ticks
        assert generate(seed, 10**15) == (state, steps, 10**15)
        validate(state, steps)
        expected = generic(*data)
        result = direct(*data)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == expected, (seed, ticks, result, expected)
    print("Passed 256 generated cases and six hand-calculated checkpoints.")


if __name__ == "__main__":
    main()
