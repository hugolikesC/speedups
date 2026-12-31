"""Check each exact answer and exhibit a direction lost by a singular step."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def apply(state, step):
    following = []
    for row in step:
        value = row[-1]
        for i, field in enumerate(state):
            value += row[i] * field
        following.append(value)
    return tuple(following)


def simulate(state, schedule, ticks):
    position = 0
    for _ in range(ticks):
        state = apply(state, schedule[position])
        position += 1
        if position == len(schedule):
            position = 0
    return state


def answers():
    # The middle reset makes each period end at (1, -7). One more tick follows.
    overwrite = (-5, 14)
    # The difference y - x gains seven per period. Two steps finish the run.
    difference = 13 + 37 * 7
    parallel = (difference + 6, 2 * difference + 2)
    # After one period y = -1 and y = 2x + 7. Later periods multiply y by five.
    final_y = -(5 ** 126)
    bigint = ((final_y - 7) // 2, final_y)
    # The third step fixes (-4, 7), then the fourth fixes (10, 12).
    pairloss = (-3, 27)
    # A period maps (x, y, z, w) to (7, x-1, y+2, z-3). Reverse after three.
    pipeline = (-10, 8, 6, 7)
    # The first period ends at (-5, 0, 3). Each later one adds 3 to x
    # and the previous x plus 2 to y. The final clearing step still reads z.
    x = -5 + 3 * 126
    y = -3 * 126 + 3 * (126 * 125 // 2)
    crossfeed = (x + 4, y + x, 0)
    # A period maps to (4, y+z-1, z+x+2), reaching (4, 2, 4) after one.
    dense = (4, 2 + 3 * 40 ** 2, 4 + 6 * 40)
    # The plane map (4-y, x+1) returns after four periods. Period 51
    # ends with (-3, -4) in that plane, giving z = -3 - 4 + 6 at period 52.
    turn = (7, -1, -1)
    return {
        "overwrite": overwrite, "parallel": parallel, "bigint": bigint,
        "pairloss": pairloss, "pipeline": pipeline, "crossfeed": crossfeed,
        "dense": dense, "turn": turn,
    }


def main():
    expected = answers()
    # Each entry pairs a zero-based step number with a nonzero input change
    # that leaves the entire affine output unchanged.
    lost = {
        "overwrite": ((1, (1, 0)),),
        "parallel": ((1, (1, -1)),),
        "bigint": ((1, (0, 1)),),
        "pairloss": ((0, (1, -1)), (2, (0, 1))),
        "pipeline": ((1, (1, 0, 0, 0)),),
        "crossfeed": ((0, (1, -1, -1)),),
        "dense": ((1, (1, -1, 1)),),
        "turn": ((1, (1, -1, 1)),),
    }
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    assert {item[0] for item in jobs} == set(expected) == set(lost)
    assert len({item[2] for item in jobs}) == 8
    for item in jobs:
        assert type(item) is tuple and len(item) == 4
        name, state, schedule, ticks = item
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert type(ticks) is int and 0 <= ticks <= 255
        assert type(state) is tuple and 1 <= len(state) <= 16
        assert all(type(v) is int and abs(v) <= 32 for v in state)
        assert type(schedule) is tuple and 2 <= len(schedule) <= 16
        for step in schedule:
            assert type(step) is tuple and len(step) == len(state)
            for row in step:
                assert type(row) is tuple and len(row) == len(state) + 1
                assert all(type(v) is int for v in row)
                # Including the homogeneous coordinate, the maximum absolute
                # row sum bounds the growth of all matrix products.
                assert sum(map(abs, row)) <= 16
        assert 6 + 4 * ticks <= 4096
        for index, vector in lost[name]:
            assert len(vector) == len(state) and any(vector)
            changed = tuple(x + y for x, y in zip(state, vector))
            assert apply(state, schedule[index]) == apply(changed, schedule[index])
        assert any(apply(apply(state, s), t) != apply(apply(state, t), s)
                   for s, t in zip(schedule, schedule[1:]))
        result = simulate(state, schedule, ticks)
        assert result == expected[name], (name, result, expected[name])


if __name__ == "__main__":
    main()
