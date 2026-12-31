"""Validate the fixtures against hand calculations and a literal simulator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for t in range(ticks):
        next_state = []
        for row in schedule[t % len(schedule)]:
            total = row[-1]
            for j, old in enumerate(state):
                total += old * row[j]
            next_state.append(total)
        state = tuple(next_state)
    return state


def expected():
    # A full reset period ends at (5,-7), then the first two updates
    # reach (-2,-6) and (6,0). A full undo period leaves the input intact.
    # A turn period takes (a,b,c) to (a+1,b+c,c).
    # A stretch period multiplies by six. Its prefix sends x to -3x-10.
    # For longtail, after j steps in one period the first coordinate
    # is (-1)**j times the sum of its starting value and 1 through j.
    # Each pair adds the negative odd index to the second coordinate.
    x, y = -7 + 15*136, 13 - 15*64
    return {
        "opening": (1, -2),
        "reflect": (3 - (-4 - 70*10),),
        "before": (6, 0),
        "after": (5, -4),
        "undo": (6, -6),
        "turn": (-3 + 66*4, 4, 2 + 65),
        "stretch": (21 * 6**32 - 10,),
        "longtail": (-x - 120, y - 49 + x + 105),
    }


def validate(vector, width):
    assert type(vector) is tuple and len(vector) == width
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in vector)


def main():
    fixtures = tuple(cases())
    assert len(fixtures) == 8 and fixtures == tuple(cases())
    answers = expected()
    assert {case[0] for case in fixtures} == set(answers)
    order_errors = set()
    for case in fixtures:
        assert type(case) is tuple and len(case) == 4
        label, state, schedule, ticks = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert type(ticks) is int and 0 <= ticks <= 255
        assert 1 <= len(state) <= 16
        validate(state, len(state))
        assert type(schedule) is tuple and 1 <= len(schedule) <= 16
        bound = 1
        for step in schedule:
            assert type(step) is tuple and len(step) == len(state)
            for row in step:
                validate(row, len(state) + 1)
                bound = max(bound, sum(map(abs, row)))
        # Bound each homogeneous matrix by its maximum absolute row sum.
        # Allow even a doubling past the requested horizon.
        size = max(1, *map(abs, state))
        assert (size * bound ** (2 * max(ticks, len(schedule)))).bit_length() <= 4096

        q, r = divmod(ticks, len(schedule))
        assert r > 0
        answer = answers[label]
        assert simulate(state, schedule, ticks) == answer, label
        complete = q * len(schedule)
        # Dropping the prefix, taking the suffix or stopping early changes
        # every answer. Moving the prefix before the periods fails on some.
        boundary = simulate(state, schedule, complete)
        assert boundary != answer, label
        assert simulate(boundary, schedule[:r], r) == answer, label
        assert simulate(boundary, schedule[-r:], r) != answer, label
        assert simulate(state, schedule, ticks - 1) != answer, label
        if ticks < 255:
            assert simulate(state, schedule, ticks + 1) != answer, label
        prefix_first = simulate(state, schedule, r)
        if simulate(prefix_first, schedule, complete) != answer:
            order_errors.add(label)
    assert {"turn", "stretch", "reflect"} <= order_errors
    print("Passed eight exact answers, dimension and growth bounds, and stopping controls.")


if __name__ == "__main__":
    main()
