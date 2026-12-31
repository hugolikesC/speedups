"""Compare hand calculations with simultaneous and deliberately sequential updates."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simultaneous(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        new = []
        for row in schedule[phase]:
            value = row[-1]
            for j, original in enumerate(state):
                value += row[j] * original
            new.append(value)
        state = tuple(new)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def overwritten(state, schedule, ticks, reverse):
    # Negative control. Each write is visible to later rows of the same step.
    values = list(state)
    order = range(len(values))
    if reverse:
        order = order[::-1]
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        for i in order:
            row = step[i]
            values[i] = row[-1] + sum(a * x for a, x in zip(row, values))
    return tuple(values)


def check_shape(label, state, schedule, ticks):
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    # The maximum absolute row sum bounds growth even for products of
    # augmented matrices with an extra constant coordinate.
    factor = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            factor = max(factor, sum(map(abs, row)))
    bound = max(1, *map(abs, state)) * factor**ticks
    assert bound.bit_length() <= 4096


def expected():
    return {
        "swap": (4, -9),
        "right": (3, -7, 2, 19, 4),
        # Three steps send (x, y, z) to (-x, 4-y, 10-z). Apply five times.
        "offset": (-5, 6, 3),
        # Five left turns followed by an exchange of the first two fields.
        "overlap": (3, 8, -2),
        # Six turns add ten each, followed by increments of -16 and 17.
        "meter": (2, -4, 9, 7 + 6 * 10 - 16 + 17),
        "fanout": (-11, 6, 6, -11),
        # The square is negation. After 23 steps take minus the first image.
        "skew": (-15, -11),
        # A complete sweep fixes position zero and rotates the other 15.
        # Fifteen sweeps cancel, then 15 more swaps rotate all 16 left.
        "braid": (-2, 5, 23, -71, 0, 8, 4, -6, 2, 96, -4, 19, 1, -7, 21, 13),
    }


def main():
    samples = tuple(cases())
    answers = expected()
    assert len(samples) == 8 and samples == tuple(cases())
    assert {sample[0] for sample in samples} == set(answers)
    for sample in samples:
        assert type(sample) is tuple and len(sample) == 4
        check_shape(*sample)
        label, state, schedule, ticks = sample
        correct = simultaneous(state, schedule, ticks)
        assert correct == answers[label], (label, correct)
        for reverse in (False, True):
            assert overwritten(state, schedule, ticks, reverse) != correct, (label, reverse)
    print("Verified eight hand answers and detected all sixteen in-place errors.")


if __name__ == "__main__":
    main()
