"""Small reference simulations and invariants for a closed carrier line."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _stroke, direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 100
    phase = 0
    for _ in range(ticks):
        output = []
        for row in schedule[phase]:
            new = row[-1]
            for index, value in enumerate(state):
                new += row[index] * value
            output.append(new)
        state = tuple(output)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def hand_trace():
    left, right = _stroke(1, 8), _stroke(0, 8)
    trace = (
        (2, 3, 5, 7, 11, 13, 100, 200),
        (13, 2, 5, 3, 7, 11, 136, 288),
        (11, 2, 13, 5, 3, 7, 175, 344),
        (7, 11, 13, 2, 5, 3, 203, 368),
        (3, 11, 7, 13, 2, 5, 233, 408),
        (5, 3, 7, 11, 13, 2, 267, 424),
        (2, 3, 5, 7, 11, 13, 305, 528),
    )
    for ticks, expected in enumerate(trace):
        assert simulate(trace[0], (left, right), ticks) == expected
        assert direct(trace[0], (left, right), ticks) == expected
    other = (13, 3, 2, 5, 7, 11, 138, 288)
    assert simulate(trace[0], (right, left), 1) == other
    assert direct(trace[0], (right, left), 1) == other


def basis_checks():
    for cells in (6, 8, 12, 16):
        for start in (0, 1):
            schedule = (_stroke(start, cells), _stroke(1 - start, cells))
            for index in range(8):
                unit = tuple(int(i == index) for i in range(8))
                expected = unit[:6] + (5, cells) if index < 6 else unit
                assert simulate(unit, schedule, 6) == expected
                assert direct(unit, schedule, 6) == expected


def verify(seed, ticks):
    assert 0 <= ticks <= 100
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3 and args == generate(seed, ticks)
    state, schedule, horizon = args
    assert type(horizon) is int and horizon == ticks
    assert generate(seed, 0) == (state, schedule, 0)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    assert type(state) is tuple and len(state) == 8
    assert all(type(x) is int and 1 <= x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 2
    for step in schedule:
        assert type(step) is tuple and len(step) == 8
        for row in step:
            assert type(row) is tuple and len(row) == 9
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
            assert row[-1] == 0
        assert all(sum(row[:6]) == 1 and row[6:8] == (0, 0) for row in step[:6])
        assert all(sum(row[j] for row in step[:6]) == 1 for j in range(6))
        assert step[6][6:8] == (1, 0) and step[7][6:8] == (0, 1)
    assert {step[1][0] for step in schedule} == {0, 1}
    cells = schedule[0][7][4]
    assert cells in (6, 8, 12, 16) and cells == schedule[1][7][4]
    expected = simulate(state, schedule, ticks)
    result = direct(*args)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    carriers = sum(state[:6])
    assert sum(result[:6]) == carriers
    assert 0 <= result[6] - state[6] <= ticks * carriers
    assert 0 <= result[7] - state[7] <= ticks * carriers * cells
    assert (max(state) + 10**15 * carriers * cells).bit_length() < 4096


if __name__ == "__main__":
    hand_trace()
    basis_checks()
    for seed in (-1, 0, 1, 2**160 + 19):
        for ticks in range(14):
            verify(seed, ticks)
    random = Random(573)
    for _ in range(384):
        verify(random.randint(-10**9, 10**9), random.randint(0, 100))
    print("Hand trace, basis checks, 56 boundary and 384 random cases passed.")
