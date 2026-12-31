"""Verify the schedules by literal simultaneous updates and independent totals."""

import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(state, schedule, ticks):
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 255
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1_000_000 for c in row)
            norm = max(norm, sum(map(abs, row)))
    # Augment the state by a constant one. The maximum absolute row sum
    # bounds each factor, even allowing a full period or an extra doubling.
    bound = max(1, *map(abs, state)) * norm ** (2 * max(ticks, len(schedule)))
    assert bound.bit_length() <= 4096


def simulate(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        result = []
        for row in schedule[position]:
            value = row[-1]
            for j, old in enumerate(state):
                value += old * row[j]
            result.append(value)
        state = tuple(result)
        assert all(type(x) is int and x.bit_length() <= 4096 for x in state)
        position += 1
        if position == len(schedule):
            position = 0
    return state


def check():
    # In a balanced cycle the middle total gains 4. The last total
    # gains three times the incoming middle total plus 7.
    cycles = 84
    middle = 4 * cycles
    accumulated = 12 * comb(cycles, 2) + 7 * cycles
    expected = {
        "lagged": (5, 5, 0),
        "inclusive": (5, 13, 10),
        "balanced": (-3, middle + 7, accumulated + 2 * middle),
        "closing": (0, 0, 9 + 9 * 2),
        "alternating": (-1, 1, 63, 63 ** 2),
        "calendar": (comb(16, 4), comb(16, 3), comb(16, 2)),
        # The weighted subtotal starts at 8 and rises by 7 each tick.
        "cancel": (131, -85, 2800, -1766, 11 + 8 * 42 + 7 * comb(42, 2)),
        # Each additional running sum raises the binomial order by one.
        "tower": tuple((-100) ** k * comb(255, k) for k in range(1, 17)),
    }
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    assert len({job[0] for job in jobs}) == 8
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, state, schedule, ticks = job
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 16
        validate(state, schedule, ticks)
        actual = simulate(state, schedule, ticks)
        assert actual == expected.pop(label), (label, actual)
    assert not expected


if __name__ == "__main__":
    check()
    print("All eight accumulator schedules verified")
