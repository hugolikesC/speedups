"""Verify the schedules with individual simultaneous steps and hand answers."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        updated = []
        for row in schedule[position]:
            value = row[-1]
            for j, old in enumerate(state):
                value += row[j] * old
                assert value.bit_length() <= 4096
            updated.append(value)
        state = tuple(updated)
        position += 1
        if position == len(schedule):
            position = 0
    return state


def validate(state, schedule, ticks):
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 1
    assert type(ticks) is int and 0 <= ticks <= 255
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    # The maximum absolute row sum bounds the augmented matrix norm,
    # including its implicit homogeneous row. Cover one extra squaring.
    norm = max(1, *(sum(abs(x) for x in row) for row in schedule[0]))
    bound = max(1, *map(abs, state)) * norm ** (1 << ticks.bit_length())
    assert bound.bit_length() <= 4096


def expected_results():
    # Two steps of the flip add 30 to x and 5 to z from this initial state.
    # From (13, -4, 6) one odd step instead gives (-20, 6, 30).
    expected = {
        "idle": (0, (-999999,)),
        "single": (1, (5, -10, 12)),
        "oddbefore": (127, (-1910, 6, 2235)),
        "even": (128, (1933, -4, 326)),
        "oddafter": (129, (-1940, 6, 2270)),
    }
    # Each entry gives the distance of this coordinate from the input.
    # By tick 15 all stages reflect a delayed copy of the ramp 1 + 3t.
    distance = (2, 7, 0, 12, 4, 9, 14, 1, 6, 11, 15, 3, 13, 8, 5, 10)
    for name, t in (("lagbefore", 15), ("lagat", 16), ("lagafter", 17)):
        result = tuple(1 + 3 * (t - k) * (-999999) ** k for k in distance)
        expected[name] = t, result
    return expected


def main():
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    expected = expected_results()
    labels = set()
    jobs = set()
    for item in inputs:
        assert type(item) is tuple and len(item) == 4
        label, state, schedule, ticks = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 12 and label not in labels
        labels.add(label)
        validate(state, schedule, ticks)
        jobs.add((state, schedule, ticks))
        target_tick, target = expected[label]
        result = simulate(state, schedule, ticks)
        assert ticks == target_tick and result == target, (label, result, target)
    assert labels == expected.keys() and len(jobs) == 8
    print("All eight period-one cases passed independent checks.")


if __name__ == "__main__":
    main()
