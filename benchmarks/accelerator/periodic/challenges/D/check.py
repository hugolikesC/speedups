"""Check the data, independent answers and sensitivity to ordering errors."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for tick in range(ticks):
        next_state = []
        for row in schedule[tick % len(schedule)]:
            value = row[-1]
            for j, x in enumerate(state):
                value += row[j] * x
            next_state.append(value)
        state = tuple(next_state)
    return state


def expected():
    # The two scalar maps compose to -6*x - 4, followed by one final 2*x + 3.
    power = (-6)**127
    growth = -2 * power - 4 * ((power - 1) // -7)

    # Substituting the three braid steps by hand gives one simultaneous pair.
    x, y = -3, 2
    for _ in range(15):
        x, y = -3*x + 3*y - 31, 3*x - 6*y + 33
    return {
        "mirror": (-6,),  # 4 maps to 3, then -6.
        "growth": (2 * growth + 3,),
        "shear": (-4 + 64*3 + 64*63//2, 7 - 64),  # (x-y+10, y-1)
        "braid": (3*x + 3*y + 15, 3*y - 4),
        "reset": (-13, 13, -19),  # Every full period ends at (21, -8, 10).
        "undo": (11, -9),  # (x+y-2, -x-4) followed by its inverse.
        "relay": (-9, 5, 12, -9),  # Last four injections, newest first.
        "cancel": (2**100 - 1, 1 - 3 * 2**99),  # 99 iterations of (2*x+1, 2*y-1).
    }


def validate(label, state, schedule, ticks):
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert all(type(x) is int and abs(x) <= 10**6 for x in state)
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1, (label, row)
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)
            norm = max(norm, sum(map(abs, row)))
    # The maximum absolute row sum also covers the implicit homogeneous row.
    # Its powers bound every partial product, even before signed cancellation.
    magnitude = max(1, *map(abs, state))
    assert (magnitude * norm**ticks).bit_length() <= 4096


def wrong_offsets(state, schedule, ticks, offsets):
    """Keep the linear product and the tail correct, changing only the bias."""
    linear = tuple(tuple(row[:-1] + (0,) for row in step) for step in schedule)
    periods, tail = divmod(ticks, len(schedule))
    for _ in range(periods):
        state = simulate(state, linear, len(schedule))
        state = tuple(x + y for x, y in zip(state, offsets))
    return simulate(state, schedule, tail)


def main():
    data = tuple(cases())
    assert len(data) == 8 and data == tuple(cases())
    answers = expected()
    assert {row[0] for row in data} == set(answers)
    tails = 0
    for case in data:
        assert type(case) is tuple and len(case) == 4
        validate(*case)
        label, state, schedule, ticks = case
        result = simulate(state, schedule, ticks)
        assert result == answers[label], (label, result, answers[label])
        assert simulate(state, schedule[::-1], ticks) != result, label
        summed = tuple(sum(step[j][-1] for step in schedule) for j in range(len(state)))
        reversed_bias = simulate((0,) * len(state), schedule[::-1], len(schedule))
        assert wrong_offsets(state, schedule, ticks, summed) != result, label
        assert wrong_offsets(state, schedule, ticks, reversed_bias) != result, label
        tail = ticks % len(schedule)
        if tail:
            tails += 1
            wrong_start = simulate(state, schedule, tail)
            assert simulate(wrong_start, schedule, ticks - tail) != result, label
    assert tails == 4
    print("8 exact answers, 8 reversed schedules, 16 offset errors and 4 misplaced tails checked")


if __name__ == "__main__":
    main()
