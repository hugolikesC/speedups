"""Check winding commands against simultaneous affine updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _finish, _layer, direct, generate


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        new = []
        for row in schedule[phase]:
            value = row[-1]
            for index, old in enumerate(state):
                value += old * row[index]
            new.append(value)
        state = tuple(new)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check_seed(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, requested = args
    assert type(requested) is int and requested == ticks
    assert args == generate(seed, ticks)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and 0 < x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 7
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert tuple(s[0][0] for s in schedule) == (1, 1, 0, 1, 1, 1, 0)
    assert tuple(row[-1] for row in schedule[-1][:3]) == state[:3]
    assert state[2] == state[0] * state[1]
    assert schedule[2][2][-1] == schedule[2][0][-1] * schedule[2][1][-1]
    narrow = schedule[0][1][-1]
    wide = schedule[3][1][-1]
    assert narrow < wide
    assert tuple(s[2][0] + s[4][0] for s in schedule) == (
        narrow, narrow - 1, narrow - 3, wide, wide - 1, wide - 2, wide - 4,
    )
    answer = direct(*args)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == simulate(*args)


def example():
    shallow = (10, 2, 20)
    deep = (20, 3, 60)
    steps = (
        _layer(4, 2), _layer(3, 3), _finish(2, deep),
        _layer(5, 1), _layer(4, 2), _layer(3, 1), _finish(2, shallow),
    )
    # The two completed spools contain 11 turns and 126 pulses, then
    # 17 turns and 361 pulses. The next spool starts with two wraps.
    hand = (
        (10, 2, 20, 100, 900),
        (12, 6, 60, 100, 900),
        (15, 9, 96, 100, 900),
        (20, 3, 60, 111, 1026),
        (21, 8, 160, 111, 1026),
        (23, 12, 244, 111, 1026),
        (24, 15, 313, 111, 1026),
        (10, 2, 20, 128, 1387),
        (12, 6, 60, 128, 1387),
    )
    for ticks, known in enumerate(hand):
        assert direct(hand[0], steps, ticks) == known == simulate(hand[0], steps, ticks)


def main():
    example()
    rng = Random(534729)
    for _ in range(240):
        check_seed(rng.randint(-10**16, 10**16), rng.randrange(78))
    for seed in (-2**100, -1, 0, 1, 2**127):
        for ticks in range(16):
            check_seed(seed, ticks)
        state, steps, _ = generate(seed, 0)
        once = direct(state, steps, 7)
        twice = direct(state, steps, 14)
        assert state[:3] == once[:3] == twice[:3]
        for i in (3, 4):
            assert twice[i] - once[i] == once[i] - state[i] > 0
    print("Passed 240 random inputs, 80 boundary checks and nine hand states")


if __name__ == "__main__":
    main()
