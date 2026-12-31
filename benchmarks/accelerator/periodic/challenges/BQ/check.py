"""Check full density and compare the literal tick loop to independent answers."""

import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        fresh = []
        for row in schedule[phase]:
            amount = row[-1]
            for i, value in enumerate(state):
                amount += row[i] * value
            fresh.append(amount)
        state = tuple(fresh)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def nonzero(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(x) is int and 0 < abs(x) <= 1_000_000 for x in values)


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, state, schedule, ticks = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 12 and type(ticks) is int and 0 <= ticks <= 255
    d = len(state)
    assert 1 <= d <= 16
    nonzero(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    # The maximum absolute row sum bounds every partial dot product in
    # a composition, even before accounting for any signed cancellation.
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            nonzero(row, d + 1)
            norm = max(norm, sum(map(abs, row)))
    bound = max(map(abs, state)) * norm**ticks
    assert bound.bit_length() <= 4096, (label, bound.bit_length())


def hand_answers():
    # After 159 rotations only one inverse step remains. Undo the shift,
    # rotate right and restore the coordinates with a dot product of 32.
    latent = (18, 0, 4) + tuple(range(4, 17))
    orbit = tuple(x + 32 * i for i, x in enumerate(latent, 1))

    # In the partial-sum basis each position gains the next old value.
    # The rightmost position gains one. Pascal's identity gives the sum.
    partials = tuple(sum(comb(211, j) for j in range(13 - i)) for i in range(12))
    shift = 2 * sum(partials) - 13 * partials[-1]
    ramp = tuple(x + shift * i for i, x in enumerate(partials, 1))
    assert max(ramp) > 2**64

    return {
        "bounce": (5, -2),  # 127 identity pairs and one reflection
        "drift": (-11 + 127 * 9, 5 - 127 * 3),
        "reset": (7 + 9, -3 - 18, 8 + 27),
        "project": (-3522, 1757, -5282),  # 30 - 128 * 14 along (2, -1, 3)
        "seesaw": (120, 182),  # 31 blocks of eight steps and three more
        "orbit": orbit,
        "ramp": ramp,
        # The underlying values gain 253 each. Frame 13 contributes
        # 9 * 782 times the vector (1, 2, 3, 4).
        "frames": (7300, 14327, 21373, 28406),
    }


def certify(label, size, schedule):
    # An affine identity holds everywhere if it holds at zero and every
    # unit vector. Check the growth law independently of the supplied start.
    for j in range(size + 1):
        x = tuple(int(k == j) for k in range(size))
        if label in ("bounce", "seesaw", "orbit"):
            cycle = {"bounce": 2, "seesaw": 8, "orbit": 16}[label]
            assert simulate(x, schedule, cycle) == x
        elif label == "drift":
            assert simulate(x, schedule, 2) == (x[0] + 9, x[1] - 3)
        elif label == "reset":
            assert simulate(x, schedule, 2) == (16, -21, 35)
        elif label == "project":
            first = simulate(x, schedule, 1)
            assert simulate(x, schedule, 2) == tuple(
                old + delta for old, delta in zip(first, (-28, 14, -42)))
        elif label == "frames":
            assert simulate(x, schedule, 16) == tuple(v + 16 for v in x)
        else:
            assert label == "ramp"
            # Undo the coordinates and check the partial-sum recurrence.
            y = simulate(x, schedule, 1)
            kx = 2 * sum(x) - 13 * x[-1]
            ky = 2 * sum(y) - 13 * y[-1]
            before = tuple(v - i * kx for i, v in enumerate(x, 1)) + (1,)
            after = tuple(v - i * ky for i, v in enumerate(y, 1))
            assert after == tuple(a + b for a, b in zip(before, before[1:]))


def main():
    samples = tuple(cases())
    assert len(samples) == 8 and samples == tuple(cases())
    answers = hand_answers()
    assert {case[0] for case in samples} == set(answers)
    for case in samples:
        validate(case)
        label, state, schedule, ticks = case
        certify(label, len(state), schedule)
        result = simulate(state, schedule, ticks)
        assert result == answers[label], (label, result, answers[label])
        if label == "orbit":
            assert simulate(state, schedule, 16) == state
        if label == "frames":
            full = tuple(x + 16 for x in state)
            assert simulate(state, schedule, 16) == full
            assert simulate(state, schedule[::-1], 16) != full
        if label == "seesaw":
            assert simulate(state, schedule, 8) == state
            assert simulate(state, schedule[::-1], ticks) != result
    print("Eight dense cases matched independent answers and passed the growth bounds.")


if __name__ == "__main__":
    main()
