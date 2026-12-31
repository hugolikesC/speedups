"""Compare literal cue playback with full simultaneous affine updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _cue, direct, generate


def generic(state, schedule, ticks):
    pos = 0
    for _ in range(ticks):
        step = schedule[pos]
        state = tuple(row[-1] + sum(a * b for a, b in zip(row, state))
                      for row in step)
        pos += 1
        if pos == len(schedule):
            pos = 0
    return state


def hand_example():
    # Initial offsets (30, 10) and (-50, 20) around the first mark.
    first, second, third = (100, 0), (0, 200), (-100, 0)
    schedule = (_cue(first, second), _cue(second, third), _cue(third, first))
    expected = (
        (130, 10, 50, 20),
        (-10, 230, 20, 250),
        (-130, -10, -50, -20),
        (110, -30, 80, -50),
        (30, 210, -50, 220),
    )
    for ticks, answer in enumerate(expected):
        assert direct(expected[0], schedule, ticks) == answer
        assert generic(expected[0], schedule, ticks) == answer
    assert generic(expected[0], schedule[::-1], 2) != expected[2]


def main():
    hand_example()
    rng = Random(40725)
    basis = ((0,) * 4,) + tuple(tuple(int(i == j) for j in range(4))
                               for i in range(4))
    for _ in range(240):
        seed = rng.randint(-10**20, 10**20)
        ticks = rng.randrange(50)
        data = generate(seed, ticks)
        assert type(data) is tuple and data == generate(seed, ticks)
        state, schedule, duration = data
        assert type(duration) is int and duration == ticks
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        assert type(state) is tuple and len(state) == 4
        assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
        assert type(schedule) is tuple and len(schedule) == 3
        for step in schedule:
            assert type(step) is tuple and len(step) == len(state)
            for row in step:
                assert type(row) is tuple and len(row) == len(state) + 1
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        observed = direct(*data)
        assert type(observed) is tuple and all(type(x) is int for x in observed)
        assert observed == generic(*data), (seed, ticks)
        assert generic(state, schedule, 2) != generic(state, schedule[::-1], 2)
        # Four three-cue circuits restore the whole affine map.
        for vector in basis:
            assert generic(vector, schedule, 12) == vector
    print("Passed the hand example, 240 comparisons, cue order and affine closure.")


if __name__ == "__main__":
    main()
