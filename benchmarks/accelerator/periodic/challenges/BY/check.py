"""Validate the projection laws and compare all eight hand results."""

import sys
from math import comb, prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        updated = []
        for row in step:
            value = row[-1]
            for j, old in enumerate(state):
                value += row[j] * old
            updated.append(value)
        state = tuple(updated)
    return state


def compose(after, before):
    d = len(before)
    columns = tuple(zip(*(before + ((0,) * d + (1,),))))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in after)


def answers():
    weight = -1_000_000
    bank = tuple(comb(125, j) * weight**j for j in range(4))
    return {
        # After 126 pairs the preserved coordinate has increased by 630.
        "forward": (635, 642),
        "reverse": (616, 618),
        "lastcopy": (14, -6, 26),
        # One pair gives (-1, -5, 6) for every initial vector.
        "dense": (-11, -10, -9),
        # The first field changes to -x-1 per pair and the second is x'+4.
        "reflect": (9, 13),
        # The first field adds the integers from -3 up to 56.
        "curve": (1595, 57, 1652, 58),
        "handoff": (-5,) * 15 + (13,),
        "wide": bank * 2,
    }


def validate(state, schedule, ticks):
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 2
    assert type(ticks) is int and 0 <= ticks <= 255
    d = len(state)
    identity = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d))
    norms = []
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert step != identity and compose(step, step) == step
        norms.append(max(1, max(sum(map(abs, row)) for row in step)))
    a, b = schedule
    assert compose(b, a) != compose(a, b)
    # Homogeneous row norms bound even the absolute intermediate sums
    # of matrix products. Either phase occurs at most ceil(ticks / 2) times.
    bound = max(1, *map(abs, state)) * prod(norms) ** ((ticks + 1) // 2)
    assert bound.bit_length() <= 4096


def main():
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    expected = answers()
    seen = set()
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, state, schedule, ticks = job
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in seen
        seen.add(label)
        validate(state, schedule, ticks)
        result = simulate(state, schedule, ticks)
        assert result == expected[label], (label, result)
    assert seen == set(expected)
    print("All eight answers, projection identities, order checks and growth bounds passed.")


if __name__ == "__main__":
    main()
