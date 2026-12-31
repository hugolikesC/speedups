"""Independent arithmetic expectations and literal simultaneous updates."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    index = 0
    for _ in range(ticks):
        next_state = []
        for row in schedule[index]:
            value = row[-1]
            for j, x in enumerate(state):
                value += row[j] * x
            next_state.append(value)
        state = tuple(next_state)
        index += 1
        if index == len(schedule):
            index = 0
    return state


def expected():
    # The shear adds -1, -2, ..., -143 to the first coordinate.
    answers = {"single": (-13 + 255 * 5, 7 - 255 * 3),
               "clones": (7 - 143 * 144 // 2, -3 - 143)}

    # Both swap schedules lose 15 per coordinate over two complete periods.
    # Twelve periods leave (-94, -79). Each remaining prefix has three steps.
    # Early swaps after two shifts, late swaps after fifteen.
    answers["early"] = (-94 - 35 - 6, -79 + 20 + 4)
    answers["late"] = (-79 - 45 + 6, -94 + 30 - 9)

    # A complete almost period gives (y-2, x-7). Eight periods subtract 36
    # from both fields. The ninth and the 15-step tail subtract 11 and 6.
    answers["almost"] = (3 - 36 - 11, -5 - 36 - 6)

    # Fourteen rotations since reset give four triple increments of three
    # followed by two rotations. Those two alone take (4,-2,9) to (9,6,2).
    answers["seam"] = (9 + 12, 6 + 12, 2 + 12)

    # A pair of reflections with offsets u,v adds (v-u,u). Five pairs
    # add (0,2) and the remaining reflection uses the old first coordinate.
    answers["bias"] = (10, 9 + 2 - 6)

    # After k four-step blocks, x = -7+2k, y = 3-7k+k². The third field
    # accumulates the closing y at each block. Three extra steps omit it.
    k = 62
    x = -7 + 2 * k
    y = 3 - 7 * k + k * k
    z = -11 + 3 * k - 7 * k * (k + 1) // 2 + k * (k + 1) * (2 * k + 1) // 6
    answers["blocks"] = (x + 2, y + x + 1, z)
    return answers


def integers(row, length):
    assert type(row) is tuple and len(row) == length
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def check():
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    answers = expected()
    labels = set()
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, state, schedule, ticks = job
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 12 and label not in labels
        labels.add(label)
        assert type(ticks) is int and 0 <= ticks <= 255
        d = len(state)
        assert 1 <= d <= 16
        integers(state, d)
        assert type(schedule) is tuple and 12 <= len(schedule) <= 16
        norm = 1
        for step in schedule:
            assert type(step) is tuple and len(step) == d
            for row in step:
                integers(row, d + 1)
                norm = max(norm, sum(map(abs, row)))
        # The augmented matrix's maximum absolute row sum bounds products,
        # including absolute partial sums of dot products before cancellation.
        assert (norm ** max(ticks, len(schedule)) * max(1, *map(abs, state))).bit_length() <= 4096
        assert simulate(state, schedule, ticks) == answers[label]
        condensed = tuple(dict.fromkeys(schedule))
        assert len(condensed) < len(schedule)
        same = simulate(state, condensed, ticks) == answers[label]
        assert same == (label in ("single", "clones"))
        if label == "single":
            assert all(entry is schedule[0] for entry in schedule)
        elif label == "clones":
            assert len({id(entry) for entry in schedule}) == len(schedule)
        elif label == "blocks":
            assert schedule == schedule[:4] * 4
            assert simulate(state, schedule[:4], ticks) == answers[label]
        elif label == "almost":
            assert schedule[:14] == schedule[:2] * 7
            assert simulate(state, schedule[:2], ticks) != answers[label]
    assert labels == set(answers)
    assert answers["early"] != answers["late"]


if __name__ == "__main__":
    check()
    print("Eight exact cases passed. Removing duplicate steps changes six answers.")
