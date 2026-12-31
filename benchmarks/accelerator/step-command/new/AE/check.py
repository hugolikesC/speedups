"""Compare a chronological queue loop with simultaneous matrix updates."""

import sys
from itertools import cycle, islice
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _batch, direct, generate


def generic(state, schedule, ticks):
    for step in islice(cycle(schedule), ticks):
        state = tuple(row[-1] + sum(a * x for a, x in zip(row, state)) for row in step)
    return state


def validate(data, ticks):
    assert type(data) is tuple and len(data) == 3
    state, schedule, count = data
    assert type(count) is int and count == ticks
    assert type(state) is tuple and len(state) == 7
    assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 4
    for step, selected in zip(schedule, (0, 1, 0, 2)):
        assert type(step) is tuple and len(step) == 7
        for row in step:
            assert type(row) is tuple and len(row) == 8
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
        for i in range(3):
            assert step[i][i] == int(i != selected)
            assert step[i + 3][i] == int(i == selected)
            assert 1 <= step[i][-1] <= 20
        assert step[6] == (1, 1, 1, 0, 0, 0, 1, 0)


def check():
    start = (4, 3, 2, 10, 20, 30, 100)
    slots = (_batch(0, 2, 1, 1), _batch(1, 3, 2, 1),
             _batch(0, 1, 4, 1), _batch(2, 2, 1, 2))
    # The opening backlogs contribute 9, 9, 11, 12 and 12 message-minutes.
    hand = ((2, 4, 3, 14, 20, 30, 109), (5, 2, 4, 14, 24, 30, 118),
            (1, 6, 5, 19, 24, 30, 129), (3, 7, 2, 19, 24, 35, 141),
            (2, 8, 3, 22, 24, 35, 153))
    for t, expected in enumerate(hand, 1):
        assert generic(start, slots, t) == direct(start, slots, t) == expected

    rng = Random(58037)
    for trial in range(248):
        seed = rng.randint(-10**12, 10**12)
        ticks = trial if trial < 12 else rng.randrange(100)
        data = generate(seed, ticks)
        validate(data, ticks)
        assert generate(seed, ticks) == data
        state, schedule, _ = data
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        observed = direct(*data)
        assert type(observed) is tuple and all(type(x) is int for x in observed)
        assert observed == generic(*data)
        # Each arriving message is either still queued or accounted as sent.
        for i in range(3):
            arrivals = sum(step[i][-1] for step in islice(cycle(schedule), ticks))
            assert observed[i] + observed[i + 3] == state[i] + state[i + 3] + arrivals

    # Each queue has been emptied after four ticks. Check the linear drift
    # on the affine basis without simulating a large number of minutes.
    _, schedule, _ = generate(90, 0)
    for i in range(8):
        point = tuple(int(j == i) for j in range(7))
        a, b, c = (generic(point, schedule, k) for k in (4, 8, 12))
        assert a[:3] == b[:3] == c[:3]
        assert all(z - y == y - x for x, y, z in zip(a, b, c))
    assert generate(1, 0)[:2] != generate(2, 0)[:2]
    print("Passed 248 generated comparisons, five hand results and affine basis checks.")


if __name__ == "__main__":
    check()
