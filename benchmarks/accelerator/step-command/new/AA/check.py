"""Check the offcut model against simultaneous affine updates."""

from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for step in islice(cycle(schedule), ticks):
        state = tuple(
            row[-1] + sum(a * value for a, value in zip(row, state))
            for row in step
        )
    return state


def example():
    # Three cuts per long piece, two per short, 3 mm kerf and 11 mm tail.
    first = ((0, 0, 0, 0, 4), (1, 0, 0, 0, 1), (3, 2, 1, 0, 0), (9, 17, 0, 1, 0))
    second = ((0, 0, 0, 0, 1), (1, 0, 0, 0, 2), (3, 2, 1, 0, 0), (9, 17, 0, 1, 0))
    initial = (2, 3, 0, 0)
    schedule = (first, second)
    expected = (initial, (4, 3, 12, 69), (1, 6, 30, 156), (4, 2, 45, 267))
    for ticks, answer in enumerate(expected):
        assert direct(initial, schedule, ticks) == answer
        assert generic(initial, schedule, ticks) == answer
    assert direct(initial, (second, first), 2) == (4, 2, 23, 146)


def validate(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, duration = args
    assert type(duration) is int and duration == ticks
    assert type(state) is tuple and len(state) == 4
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert step[2:] == schedule[0][2:]
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    result = direct(*args)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == generic(*args)
    assert generate(seed, ticks) == args

    # Account for every millimetre in the opening bins and incoming batches.
    cuts, losses = schedule[0][2:]
    short_mm = 60 * cuts[1] + losses[1]
    long_mm = 60 * cuts[0] + losses[0] + short_mm

    def material(values):
        longs, shorts, pieces, waste = values
        return longs * long_mm + shorts * short_mm + pieces * 60 + waste

    incoming = sum(
        step[0][-1] * long_mm + step[1][-1] * short_mm
        for step in islice(cycle(schedule), ticks)
    )
    assert material(result) == material(state) + incoming
    assert direct(state, schedule, 1) != direct(state, schedule[::-1], 1)


def main():
    example()
    for seed in (0, -1, 1, -(1 << 160), 1 << 200):
        for ticks in range(10):
            validate(seed, ticks)
    rng = Random(72613)
    for _ in range(240):
        validate(rng.randrange(-(1 << 80), 1 << 80), rng.randrange(51))
    print("Passed hand example, 50 boundary cases and 240 random cases.")


if __name__ == "__main__":
    main()
