"""Independent checks for a four-cue dolly move."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * value for j, value in enumerate(state))
                      for row in step)
    return state


def check_vector(vector, size):
    assert type(vector) is tuple and len(vector) == size
    assert all(type(value) is int and abs(value) <= 1_000_000 for value in vector)


def hand_example():
    # Relative velocities (2,1), (-1,3), (-2,-1), (1,-3) on a belt
    # moving one micrometre per frame. The lap takes twelve frames.
    schedule = (
        ((1, 0, 2, 0, -3), (0, 1, 0, 2, 2), (0, 0, 1, 0, -3), (0, 0, 0, 1, 2)),
        ((1, 0, 4, 0, -2), (0, 1, 0, 4, -8), (0, 0, 1, 0, -1), (0, 0, 0, 1, -4)),
        ((1, 0, 2, 0, 3), (0, 1, 0, 2, -2), (0, 0, 1, 0, 3), (0, 0, 0, 1, -2)),
        ((1, 0, 4, 0, 2), (0, 1, 0, 4, 8), (0, 0, 1, 0, 1), (0, 0, 0, 1, 4)),
    )
    expected = ((10, 20, 3, 1), (13, 24, 0, 3), (11, 28, -1, -1),
                (12, 24, 2, -3), (22, 20, 3, 1), (25, 24, 0, 3))
    for i, answer in enumerate(expected):
        assert simulate(expected[0], schedule, i) == answer
        assert direct(expected[0], schedule, i) == answer


def verify(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and args == generate(seed, ticks)
    state, schedule, count = args
    assert type(count) is int and count == ticks
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    check_vector(state, 4)
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == 4
        for row in step:
            check_vector(row, 5)
        a, b, c, d = step
        frames = a[2]
        assert frames == b[3] and frames > 0 and frames % 2 == 0
        assert 2*a[4] == frames*c[4] and 2*b[4] == frames*d[4]
        assert c[:4] == (0, 0, 1, 0) and d[:4] == (0, 0, 0, 1)

    # The mean of velocities at opposite marks is the belt velocity.
    opposite = simulate(state, schedule, 2)
    belt_twice = state[2] + opposite[2]
    assert 600 <= belt_twice <= 3000 and belt_twice % 2 == 0
    assert state[3] + opposite[3] == 0
    frames = sum(step[0][2] for step in schedule)
    lap = (state[0] + frames * (belt_twice // 2), *state[1:])
    assert simulate(state, schedule, 4) == direct(state, schedule, 4) == lap

    swapped = (schedule[1], schedule[0], schedule[2], schedule[3])
    assert simulate(state, swapped, 2) != opposite
    for t in (0, 1, 2, 3, count):
        answer = direct(state, schedule, t)
        assert type(answer) is tuple and all(type(value) is int for value in answer)
        assert answer == simulate(state, schedule, t), (seed, t)
    assert args == generate(seed, ticks)


def main():
    hand_example()
    rng = Random(3047)
    for _ in range(256):
        verify(rng.randint(-10**12, 10**12), rng.randint(0, 64))
    for seed in (0, -1, 2**160 + 7):
        verify(seed, 19)
    print("Passed 256 random moves, three seed boundaries and six hand-calculated states.")


if __name__ == "__main__":
    main()
