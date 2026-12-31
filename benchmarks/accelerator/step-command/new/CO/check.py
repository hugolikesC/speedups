"""Check exact page positions, signed offset sums and phase order."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        state = tuple(
            row[-1] + sum(c * x for c, x in zip(row[:-1], state, strict=True))
            for row in step
        )
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def validate(data, ticks):
    assert type(data) is tuple and len(data) == 3
    state, schedule, length = data
    assert type(length) is int and length == ticks
    assert type(state) is tuple and len(state) == 3
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) in (2, 4)
    pitch = schedule[0][0][-1]
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert step[0] == (1, 0, 0, pitch)
        assert step[1][:3] == (0, 1, 0)
        assert step[2] == (-1, 1, 1, 0)
        assert abs(step[1][3] - pitch) <= 3
    assert sum(step[1][3] for step in schedule) == pitch * len(schedule)


def example():
    state = (101, 100, 0)
    schedule = tuple(
        ((1, 0, 0, 801), (0, 1, 0, feed), (-1, 1, 1, 0))
        for feed in (800, 804, 800, 800)
    )
    # Individual offsets are -1, -2, 1, 0, then -1 again.
    answers = (
        (101, 100, 0),
        (902, 900, -1),
        (1703, 1704, -3),
        (2504, 2504, -2),
        (3305, 3304, -2),
        (4106, 4104, -3),
    )
    for ticks, expected in enumerate(answers):
        assert direct(state, schedule, ticks) == expected
        assert generic(state, schedule, ticks) == expected
    # Swapping the first feeds keeps the final positions but changes the total.
    swapped = (schedule[1], schedule[0], schedule[2], schedule[3])
    assert direct(state, swapped, 4) == (3305, 3304, 2)


def main():
    example()
    draw = Random(608).getrandbits
    for _ in range(256):
        seed = draw(66) - (1 << 65)
        ticks = draw(6)
        data = generate(seed, ticks)
        validate(data, ticks)
        assert data == generate(seed, ticks)
        assert generate(seed, 10**15) == (data[0], data[1], 10**15)
        result = direct(*data)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == generic(*data), (seed, ticks, result)
    print("Checked 256 random runs and hand-calculated page offsets.")


if __name__ == "__main__":
    main()
