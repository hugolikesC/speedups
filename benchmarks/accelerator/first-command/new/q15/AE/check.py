"""Check the cue loop against simultaneous integer row updates."""

import os
import sys
from itertools import cycle
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def generic(state, schedule, ticks):
    for _, step in zip(range(ticks), cycle(schedule)):
        state = tuple(row[-1] + sum(k * x for k, x in zip(row[:-1], state))
                      for row in step)
    return state


def validate(data, ticks):
    assert type(data) is tuple and len(data) == 3
    state, schedule, count = data
    assert type(count) is int and count == ticks and 0 <= count <= 10**15
    assert type(state) is tuple and len(state) == 6
    assert all(type(v) is int and abs(v) <= 10**6 for v in state)
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 10**6 for v in row)


def check_hand():
    # Eight frames at 250 and 125 millidegrees per frame add 2000 and
    # 1000 millidegrees. Only the left shutter gains the first 320 ms.
    state, schedule, _ = generate(0, 0)
    expected = (
        (-32000, 18000, 250, 125, 4000, 1280),
        (-30000, 19000, -250, 125, 4320, 1280),
        (-34000, 21000, -250, -125, 4320, 1920),
        (-36000, 20000, 250, -125, 4640, 2240),
        (-32000, 18000, 250, 125, 4640, 2240),
        (-30000, 19000, -250, 125, 4960, 2240),
    )
    for ticks, result in enumerate(expected):
        assert direct(state, schedule, ticks) == generic(state, schedule, ticks) == result
    swapped = (schedule[1], schedule[0], *schedule[2:])
    assert direct(state, swapped, 2) == generic(state, swapped, 2) != expected[2]


def check_period(schedule):
    # A whole cycle is a pure translation on every input, including the
    # basis vectors. Both counters remain additive at every partial phase.
    shift = generic((0,) * 6, schedule, 4)
    short, long = schedule[0][0][2], schedule[1][0][2]
    assert shift == (0, 0, 0, 0, 80 * short, 40 * (short + long))
    for count in range(1, 5):
        offset = generic((0,) * 6, schedule, count)
        periods = (10**15 - count) // 4
        for v, delta in zip(offset, shift):
            assert (10**6 + v + periods * delta).bit_length() <= 60
        for i in range(6):
            basis = tuple(int(j == i) for j in range(6))
            column = tuple(a-b for a, b in zip(generic(basis, schedule, count), offset))
            assert max(map(abs, column)) <= short + long
            if count == 4 or i >= 4:
                assert column == basis


def main():
    check_hand()
    rng = Random(81509)
    observed = set()
    for _ in range(260):
        seed = rng.randint(-10**20, 10**20)
        ticks = rng.randint(0, 81)
        data = generate(seed, ticks)
        validate(data, ticks)
        state, schedule, _ = data
        large = generate(seed, 10**15)
        validate(large, 10**15)
        assert large[:2] == (state, schedule)
        expected = generic(*data)
        answer = direct(*data)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (seed, ticks)
        assert data == generate(seed, ticks)
        if schedule not in observed:
            check_period(schedule)
            observed.add(schedule)
    assert len(observed) > 1
    print("260 random cases, hand calculations and period identities verified")


if __name__ == "__main__":
    main()
