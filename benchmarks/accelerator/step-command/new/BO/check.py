"""Check cue order, simultaneous updates and the full phrase displacement."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 128
    cursor = 0
    for _ in range(ticks):
        state = tuple(row[-1] + sum(v * row[j] for j, v in enumerate(state))
                      for row in schedule[cursor])
        cursor += 1
        if cursor == len(schedule):
            cursor = 0
    return state


def check_tuple(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(x) is int and abs(x) <= 10**6 for x in values)


def hand_example():
    # Pan speeds 2, 4, 4, 2 move the whole design 12 units to the right.
    schedule = tuple(
        ((1, 0, 1, -1, 0), (0, 1, 1, 1, 0), (0, 0, 1, 0, dp), (0, 0, 0, 1, ds))
        for dp, ds in ((2, 0), (0, -8), (-2, 0), (0, 8))
    )
    poses = (
        (7000, 9000, 2, 4),
        (6998, 9006, 4, 4),
        (6998, 9014, 4, -4),
        (7006, 9014, 2, -4),
        (7012, 9012, 2, 4),
        (7010, 9018, 4, 4),
    )
    for ticks, expected in enumerate(poses):
        assert direct(poses[0], schedule, ticks) == expected == generic(poses[0], schedule, ticks)


def check():
    hand_example()
    rng = Random(594)
    lengths = set()
    for _ in range(256):
        seed = rng.randint(-10**12, 10**12)
        ticks = rng.randrange(129)
        args = generate(seed, ticks)
        assert type(args) is tuple and args == generate(seed, ticks)
        start, schedule, duration = args
        assert type(duration) is int and duration == ticks
        assert generate(seed, 10**15) == (start, schedule, 10**15)
        check_tuple(start, 4)
        size = len(schedule)
        lengths.add(size)
        assert type(schedule) is tuple and size in (4, 6, 8, 10)
        for step in schedule:
            assert type(step) is tuple and len(step) == 4
            for row in step:
                check_tuple(row, 5)
        result = direct(*args)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == generic(*args), (seed, ticks)
        left, right, pan, spread = start
        assert result[1] - result[0] >= right - left
        end = generic(start, schedule, size)
        shift = end[0] - left
        assert shift != 0 and end == (left + shift, right + shift, pan, spread)
        assert direct(start, schedule, 2*size) == (left + 2*shift, right + 2*shift, pan, spread)
    assert lengths == {4, 6, 8, 10}
    print("Passed 256 random comparisons, phrase identities and six hand-calculated poses")


if __name__ == "__main__":
    check()
