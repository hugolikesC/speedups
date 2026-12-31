"""Check simultaneous updates, rack conservation and the four-tour order."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _step, direct, generate


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        state = tuple(row[-1] + sum(row[i] * state[i] for i in range(len(state)))
                      for row in step)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def validate(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, requested = args
    assert type(requested) is int and requested == ticks
    assert type(state) is tuple and len(state) == 8
    assert all(type(x) is int and 0 < x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 4
    assert args == generate(seed, ticks)
    assert (state, schedule) == generate(seed, 10**15)[:2]

    opening = (145, 100, 180, 74)
    closing = (91, 178, 125, 202)
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert opening[i] <= step[4][0] == step[6][0] <= opening[i] + 20
        assert closing[i] <= step[5][1] == step[7][1] <= closing[i] + 20

    result = direct(*args)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == simulate(*args)
    assert sorted(result[:3]) == sorted(state[:3])
    assert sum(result[3:6]) - sum(state[3:6]) == sum(result[6:]) - sum(state[6:])


def hand_example():
    state = (2, 3, 4, 10, 20, 30, 100, 200)
    schedule = tuple(_step(a, b) for a, b in ((5, 7), (11, 13), (17, 19), (23, 29)))
    # The gallery increments are (10,21), (44,26), (51,76), (46,87), (20,14).
    expected = (
        state,
        (4, 2, 3, 30, 20, 41, 110, 221),
        (3, 4, 2, 41, 74, 46, 154, 247),
        (2, 3, 4, 46, 92, 150, 205, 323),
        (4, 2, 3, 150, 92, 179, 251, 410),
        (3, 4, 2, 179, 170, 106, 271, 424),
    )
    for ticks, answer in enumerate(expected):
        assert direct(state, schedule, ticks) == simulate(state, schedule, ticks) == answer


def full_rotation(seed):
    # In twelve slots every rack hears each of the four clips in both rooms.
    state, schedule, ticks = generate(seed, 12)
    maps = sum(step[4][0] for step in schedule)
    models = sum(step[5][1] for step in schedule)
    racks = state[:3]
    usage = tuple(old + n * (maps + models) for n, old in zip(racks, state[3:6]))
    gallery = (state[6] + maps * sum(racks), state[7] + models * sum(racks))
    assert direct(state, schedule, ticks) == racks + usage + gallery


if __name__ == "__main__":
    hand_example()
    rng = Random(743286)
    for _ in range(240):
        validate(rng.randint(-10**18, 10**18), rng.randrange(64))
    for seed in (-2**130, -1, 0, 1, 2**145):
        full_rotation(seed)
        for ticks in (0, 1, 3, 4, 5, 11, 12, 13):
            validate(seed, ticks)
    print("Passed 240 random trials, 40 boundaries, five full rotations and a hand example")
