"""Check generated shifts, visit order and exact person-minute totals."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 100
    for index in range(ticks):
        step = schedule[index % len(schedule)]
        state = tuple(row[-1] + sum(w * v for w, v in zip(row[:-1], state))
                      for row in step)
    return state


def check_shape(inputs):
    assert type(inputs) is tuple and len(inputs) == 3
    state, schedule, ticks = inputs
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 6
    assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 5
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)


def check_handover():
    state, schedule, _ = generate(0, 6)
    # Counts at the start of each block give active crews of 5, 6, 7,
    # 5, 6 and 7, with 12, 28, 7, 24, 8 and 12 visitors respectively.
    expected = (
        (2, 3, 4, 12, 105, 105),
        (4, 2, 3, 28, 205, 445),
        (3, 4, 2, 7, 445, 1805),
        (2, 3, 4, 24, 550, 2015),
        (4, 2, 3, 8, 700, 2885),
        (3, 4, 2, 12, 790, 3095),
        (2, 3, 4, 28, 930, 3475),
    )
    for ticks, answer in enumerate(expected):
        assert direct(state, schedule, ticks) == answer
        assert generic(state, schedule, ticks) == answer
    assert direct(state, schedule[::-1], 1) != expected[1]


def check_rotation(state, schedule):
    # Over three programmes, each team is on duty twice per block.
    visitors = state[3]
    minutes = guest_minutes = 0
    for step in schedule:
        duration = step[4][0]
        assert duration > 0 and visitors >= 0
        minutes += duration
        guest_minutes += duration * visitors
        visitors += step[3][-1]
    assert visitors == state[3]
    duty = 2 * sum(state[:3]) * minutes
    target = state[:4] + (state[4] + duty, state[5] + duty + 3 * guest_minutes)
    assert direct(state, schedule, 15) == target


def main():
    check_handover()
    rng = Random(6003)
    for trial in range(240):
        seed = rng.randrange(-10**22, 10**22)
        ticks = rng.randrange(101)
        inputs = generate(seed, ticks)
        check_shape(inputs)
        state, schedule, count = inputs
        assert count == ticks and inputs == generate(seed, ticks)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        answer = direct(*inputs)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == generic(*inputs), (trial, seed, count)
        assert inputs == generate(seed, ticks)
        check_rotation(state, schedule)
    print("240 generated checks, rotation identities and handovers passed")


if __name__ == "__main__":
    main()
