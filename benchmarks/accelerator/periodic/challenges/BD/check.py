"""Validate all eight schedules against independent endpoint calculations."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def simulate(state, schedule, ticks):
    for t in range(ticks):
        after = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for j, previous in enumerate(state):
                value += previous * row[j]
            assert value.bit_length() <= 4096
            after.append(value)
        state = tuple(after)
    return state


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, state, schedule, ticks = case
    assert type(label) is str and 1 <= len(label) <= 12
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            norm = max(norm, sum(map(abs, row)))
    # Augment with a constant 1. The maximum absolute row sum bounds
    # every matrix product, including a whole extra period and a square.
    bound = max(1, *map(abs, state)) * norm ** (2 * (ticks + len(schedule)))
    assert bound.bit_length() <= 4096


def hand_answers():
    # Each three-step cycle adds 3 to a and the old a plus 2 to d.
    q = 73
    a = -7 + 3 * q
    d = 11 - 5 * q + 3 * q * (q - 1) // 2

    # One scatter and gather maps (x, y) to (2y-1, 2x+1).
    # Two periods therefore give (4x+1, 4y-1). Apply 63 such pairs.
    factor = 4**63
    drift = (factor - 1) // 3
    x, y = 5 * factor + drift, -2 * factor - drift

    # The last eight past samples before sample 14, newest first.
    # The first copies have no bias. Every later hop adds or subtracts 1.
    past = (3, -7, 8, 1, -4, 13, 9, -2)
    echo = [14]
    for distance, sample in enumerate(past):
        echo.extend((sample + distance, sample - distance))
    return {
        "fanout": (-5, 13, 13, -4),
        "lagged": (4, 5, -2, 3, 17),
        "restore": (-4, a + 3, 2, d + 1),
        "erase": (7, 7, 0, -1),
        "relay": (2 * y - 1, 2 * x + 1, 7, 2, 9, 4),
        "echo": tuple(echo[:16]),
        "masked": (6, -8, 8, 8),
        "before": (-1_000_005, -1_999_999, -2),
    }


def main():
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    answers = hand_answers()
    seen = set()
    for case in suite:
        validate(case)
        label, state, schedule, ticks = case
        assert label not in seen
        seen.add(label)
        result = simulate(state, schedule, ticks)
        assert result == answers[label], (label, result, answers[label])
        if label == "relay":
            assert all(any(not any(step[i][:-1]) for step in schedule)
                       for i in range(len(state)))
            assert result != simulate((0,) * len(state), schedule, ticks)
            assert max(abs(x) for x in result) > 2**64
        if label == "masked":
            assert all(any(any(row[:-1]) for row in step) for step in schedule)
            for initial in (state, (1, 2, 3, 4), (-9, -1, 8, 3)):
                assert simulate(initial, schedule, 3) == (-2, 6, -2, -8)
        if label == "before":
            assert simulate(state, schedule, ticks + 1) == (7, 8, 9)
    assert seen == set(answers)
    print("All eight endpoints, reset conditions and matrix size bounds passed")


if __name__ == "__main__":
    main()
