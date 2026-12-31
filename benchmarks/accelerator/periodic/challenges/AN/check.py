"""Check one-field cases by plain simulation and scalar identities."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
        assert all(abs(x).bit_length() <= 4096 for x in state)
    return state


def check_shape(item):
    assert type(item) is tuple and len(item) == 4
    label, state, schedule, ticks = item
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 16
    assert type(state) is tuple and len(state) == 1
    assert type(state[0]) is int and abs(state[0]) <= 1000000
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == 1
        row, = step
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    # A composed slope is a product. Its offset is a sum of at most
    # span terms, each one offset times a partial product. Cover even
    # the next doubled period in a binary powering implementation.
    period = len(schedule)
    span = period * (1 << (ticks // period).bit_length())
    scale = max(1, max(abs(step[0][0]) for step in schedule))
    bias = max(abs(step[0][1]) for step in schedule)
    bound = scale**span * (1 + abs(state[0]) + span * bias)
    assert span >= ticks and bound.bit_length() <= 4096


def main():
    # In stall the complete period sends x to -8x + 47, multiplying
    # 9x - 47 by -8. In powers the transformed coordinate is 32769x + 10^6.
    stall_after_19 = (47 - 2 * (-8)**19) // 9
    powered = (32770 * 1000000 * (-32768)**255 - 1000000) // 32769
    expected = {
        "idle": -1000000,
        "single": 4000000,
        "drift": 9 - (5 - 13 * 127),
        "reflect": -22,
        "reset": 3 * 23 - 7,
        "stall": 25 - 4 * stall_after_19,
        "balanced": 7,
        "powers": powered,
    }
    tests = tuple(cases())
    assert len(tests) == 8 and tests == tuple(cases())
    assert {item[0] for item in tests} == expected.keys()
    assert len({item[1:] for item in tests}) == 8
    for item in tests:
        check_shape(item)
        name, state, schedule, ticks = item
        result = simulate(state, schedule, ticks)
        assert type(result[0]) is int and result == (expected[name],), name
    print("All eight scalar schedules, bounds and independent answers passed.")


if __name__ == "__main__":
    main()
