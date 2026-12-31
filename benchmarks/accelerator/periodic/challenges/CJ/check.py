"""Validate the two-component schedules and check all final states."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        result = []
        for row in schedule[phase]:
            value = row[-1]
            for j, x in enumerate(state):
                value += row[j] * x
            result.append(value)
        state = tuple(result)
        assert all(type(x) is int and x.bit_length() <= 4096 for x in state)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def components(step):
    # Start with isolated fields. Either direction connects two fields.
    groups = [{i} for i in range(len(step))]
    for i, row in enumerate(step):
        for j, c in enumerate(row[:-1]):
            if c and j not in groups[i]:
                merged = groups[i] | groups[j]
                for k in merged:
                    groups[k] = merged
    other = set(range(len(step))) - groups[0]
    assert other and all(groups[j] == other for j in other)
    return groups[0], other


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, state, schedule, ticks = case
    assert type(label) is str and 1 <= len(label) <= 12
    assert label.isascii() and label.islower() and label.isalpha()
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16

    # Bound the augmented matrix product by absolute row sums. Each
    # individual step norm is at least one due to the homogeneous row.
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        largest = 1
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1_000_000 for c in row)
            largest = max(largest, sum(map(abs, row)))
        norm *= largest
    rounds = (ticks + len(schedule) - 1) // len(schedule)
    bound = max(1, *map(abs, state)) * norm**rounds
    assert bound.bit_length() <= 4096

    left, right = components(schedule[0])
    assert any(any(step[i][j] for i in left for j in right)
               and any(step[j][i] for i in left for j in right)
               for step in schedule[1:ticks])
    # Deleting every cross edge would give the wrong final state.
    isolated = tuple(tuple(tuple(c if (i in left) == (j in left) else 0
                                 for j, c in enumerate(row[:-1])) + (row[-1],)
                           for i, row in enumerate(step))
                     for step in schedule)
    actual = simulate(state, schedule, ticks)
    assert actual != simulate(state, isolated, ticks), label
    return actual


def main():
    data = tuple(cases())
    assert len(data) == 8 and data == tuple(cases())
    x, y = 8 + 64 * 500000, -3 - 64 * 300000
    ring = next(state for label, state, _, _ in data if label == "rings")
    # 126 complete rotations to the right have the effect of two to the left.
    rotated = ring[2:] + ring[:2]
    expected = {
        "swap": (8, -6),
        # Two periods add (9, -9). One period and one drift follow 63 pairs.
        "mix": (7 + 63 * 9 + 1, -3 - 63 * 9 - 2),
        # Pair j adds -2j and 3-2j to the two ledgers, for j from 0 to 9.
        "banks": (-7, -4 - 90, -11, 9 + 30 - 90),
        "braid": (-5, -2, 0, 4),
        # First reset leaves (0, 5, 7). The next five cycles add 11 each.
        "clearing": (11, 71, -60),
        "hidden": (1_000_000 * x + y, 999999 * x + y),
        # Seven pairs subtract 124 each. Then exchange and drift once more.
        "late": (-239 - 7 * 124 + 120, 120 - 7 * 124 - 240),
        "rings": (rotated[7],) + rotated[:7] + (rotated[15],) + rotated[8:15],
    }
    for case in data:
        result = validate(case)
        label = case[0]
        assert label in expected and result == expected.pop(label), (label, result)
    assert not expected
    print("Eight exact results, coupling checks and matrix growth bounds passed")


if __name__ == "__main__":
    main()
