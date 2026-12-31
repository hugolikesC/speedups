"""Check the batch process and its simultaneous integer updates."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    for t in range(ticks):
        state = tuple(
            row[-1] + sum(a * b for a, b in zip(row[:-1], state))
            for row in schedule[t % len(schedule)]
        )
    return state


def fields(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in values)


def check_example():
    # The first sealed load contains 48 kits. The 90 kits packed on the
    # first tick only appear in the sealed total on the second tick.
    schedule = tuple(
        (
            (0, 0, 0, 0, 0, empty),
            (1, 0, 0, 0, 0, 0),
            (size, 0, 0, 0, 0, 0),
            (0, 1, 0, 1, 0, 0),
            (0, 0, 1, 0, 1, 0),
        )
        for empty, size in ((18, 6), (20, 12), (16, 8), (14, 4))
    )
    expected = (
        (15, 12, 48, 40, 320),
        (18, 15, 90, 52, 368),
        (20, 18, 216, 67, 458),
        (16, 20, 160, 85, 674),
        (14, 16, 64, 105, 834),
        (18, 14, 84, 121, 898),
        (20, 18, 216, 135, 982),
    )
    for ticks, result in enumerate(expected):
        assert direct(expected[0], schedule, ticks) == result
        assert evaluate(expected[0], schedule, ticks) == result


def main():
    check_example()
    rng = Random(72509)
    for _ in range(240):
        seed = rng.randrange(-(1 << 80), 1 << 80)
        ticks = rng.randrange(33)
        args = generate(seed, ticks)
        assert type(args) is tuple and args == generate(seed, ticks)
        state, schedule, n = args
        assert type(n) is int and n == ticks
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        fields(state, 5)
        assert type(schedule) is tuple and len(schedule) == 4
        for step, size in zip(schedule, (6, 12, 8, 4)):
            assert type(step) is tuple and len(step) == 5
            for row in step:
                fields(row, 6)
            assert step[2][0] == size and 12 <= step[0][-1] <= 43
        result = direct(*args)
        fields(result, 5)
        assert result == evaluate(*args)
    print("Passed the manual trace and 240 randomized comparisons.")


if __name__ == "__main__":
    main()
