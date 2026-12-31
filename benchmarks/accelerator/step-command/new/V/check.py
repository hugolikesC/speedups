"""Check the shop ledger against simultaneous row evaluation."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    index = 0
    for _ in range(ticks):
        step = schedule[index]
        state = tuple(
            row[-1] + sum(a * x for a, x in zip(row[:-1], state))
            for row in step
        )
        index += 1
        if index == len(schedule):
            index = 0
    return state


def check_shape(state, schedule, ticks):
    assert type(state) is tuple and len(state) == 4
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 3
    assert type(ticks) is int and 0 <= ticks <= 10**15
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
            assert sum(row) - 1 <= 1932
        assert step[0][:4] == (1, 0, 0, 0)
        assert step[1][:4] == (0, 1, 0, 0)
        assert step[2][0] == step[2][1] and step[2][2:] == (1, 0, 0)
        assert step[3][2:4] == (0, 1)


def hand_example():
    # Each set costs 5 cents per notice, 20 per plan and 50 for assembly.
    # Four, ten and sixteen sets go out before the meeting cycle repeats.
    state = (16, 4, 20, 210)
    schedule = (
        ((1, 0, 0, 0, 2), (0, 1, 0, 0, 1), (4, 4, 1, 0, 0), (20, 80, 0, 1, 200)),
        ((1, 0, 0, 0, 1), (0, 1, 0, 0, 0), (10, 10, 1, 0, 0), (50, 200, 0, 1, 500)),
        ((1, 0, 0, 0, 3), (0, 1, 0, 0, 2), (16, 16, 1, 0, 0), (80, 320, 0, 1, 800)),
    )
    ledger = (
        state,
        (18, 5, 100, 1050),
        (19, 5, 330, 3450),
        (22, 7, 714, 7370),
        (24, 8, 830, 8570),
    )
    for ticks, expected in enumerate(ledger):
        assert direct(state, schedule, ticks) == expected
        assert generic(state, schedule, ticks) == expected
    reversed_order = schedule[::-1]
    assert direct(state, reversed_order, 3) == generic(state, reversed_order, 3) != ledger[3]


def check():
    hand_example()
    rng = Random(51972)
    for _ in range(240):
        seed = rng.randint(-(1 << 80), 1 << 80)
        ticks = rng.randint(0, 42)
        data = generate(seed, ticks)
        assert type(data) is tuple and len(data) == 3
        state, schedule, returned_ticks = data
        check_shape(*data)
        assert returned_ticks == ticks
        assert data == generate(seed, ticks)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        got = direct(*data)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == generic(*data), (seed, ticks, got)
    horizon = 10**15
    bound = 1 + 1932 * horizon + 1932**2 * horizon * (horizon - 1) // 2
    assert (bound * 1_000_000).bit_length() < 4096


if __name__ == "__main__":
    check()
