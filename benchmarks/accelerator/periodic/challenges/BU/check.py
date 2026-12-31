"""Verify the fixtures with direct steps, composition and separate answers."""

from itertools import combinations
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    phase = 0
    bound = max(1, *map(abs, state))
    for _ in range(ticks):
        step = schedule[phase]
        updated = []
        for row in step:
            total = row[-1]
            for j, value in enumerate(state):
                total += row[j] * value
            updated.append(total)
        state = tuple(updated)
        # Include the last row of the homogeneous transition matrix. The
        # product of these norms bounds all subproducts and partial dot sums.
        bound *= max(1, *(sum(map(abs, row)) for row in step))
        assert bound.bit_length() <= 4096 and max(map(abs, state)) <= bound
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def compose(after, before):
    indices = range(len(before))
    matrix = tuple(tuple(sum(row[k] * before[k][j] for k in indices)
                         for j in indices) for row in after)
    offset = tuple(row[-1] + sum(row[k] * before[k][-1] for k in indices)
                   for row in after)
    return matrix, offset


def validate(state, schedule, ticks):
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    distinct = tuple(dict.fromkeys(schedule))
    assert len(distinct) >= 2
    for a, b in combinations(distinct, 2):
        ab, bias_ab = compose(a, b)
        ba, bias_ba = compose(b, a)
        assert ab == ba and bias_ab != bias_ba


def main():
    # Each cascade pair adds y+z to x, z+3 to y, and -1 to z.
    n = 125
    cascade = (5 - 5*n + 4*comb(n, 2) - comb(n, 3), -7 + 5*n - comb(n, 2), 2 - n)
    # For the large case the pair is I + 10**6 N with N a left shift.
    large = tuple(-comb(127, k) * 1000000**k for k in range(7, -1, -1))
    answers = {
        "mirrors": (-4,),                 # Each pair subtracts nine.
        "partial": (18,),                 # 127 negations then add five.
        "project": (-7, 3),               # Every pair produces this constant.
        "undo": (1757, 127),              # 125 shifts by (12,1) then one shear.
        "cascade": cascade,
        "turn": (352, 365, 359, 370),     # Four periods add 17 to each field.
        "dense": (-3352, -3192),          # Each period reduces x-y by two.
        "large": large,
    }
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    seen = set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, state, schedule, ticks = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in seen
        seen.add(label)
        validate(state, schedule, ticks)
        result = simulate(state, schedule, ticks)
        reverse = simulate(state, schedule[::-1], ticks)
        assert result == answers[label], (label, result, answers[label])
        assert result != reverse, label
        if label == "large":
            assert reverse == state
    assert seen == set(answers)


if __name__ == "__main__":
    main()
