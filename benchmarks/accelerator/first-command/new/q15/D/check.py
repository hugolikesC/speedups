"""Small literal comparisons for the mug service roster."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _interval, direct, generate


def check_row(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def generic(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        rows = schedule[phase]
        state = tuple(
            row[-1] + sum(a * b for a, b in zip(row[:-1], state))
            for row in rows
        )
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def hand_example():
    # The first basket washes four earlier returns and five new mugs.
    # It costs 2000 + 9 * 40 ml. The four earlier mugs waited 60 mug-minutes.
    opening = (31, 17, 4, 0, 0, 5, 0, 0)
    schedule = (
        _interval(5, 2, 40, 0, 2000),
        _interval(3, 1, 0, 0, 0),
        _interval(4, 3, 0, 65, 2000),
        _interval(6, 3, 40, 0, 2000),
        _interval(4, 1, 0, 65, 2000),
    )
    answers = (
        opening,
        (26, 20, 0, 2, 9, 0, 60, 2360),
        (32, 19, 3, 3, 0, 0, 90, 2360),
        (28, 16, 7, 0, 0, 6, 180, 4750),
        (22, 19, 0, 3, 13, 0, 285, 7270),
        (31, 18, 4, 0, 0, 4, 330, 9530),
        (26, 20, 0, 2, 9, 0, 390, 11890),
    )
    for t, answer in enumerate(answers):
        assert generic(opening, schedule, t) == answer
        assert direct(opening, schedule, t) == answer


def small_cases():
    rng = Random(62493)
    periods = set()
    for case in range(240):
        seed = rng.getrandbits(74) - (1 << 73)
        ticks = rng.randrange(67)
        data = generate(seed, ticks)
        assert type(data) is tuple and len(data) == 3
        state, schedule, count = data
        assert type(count) is int and count == ticks
        assert data == generate(seed, ticks)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        assert 3 <= len(state) <= 10
        check_row(state, 8)
        assert type(schedule) is tuple and 1 <= len(schedule) <= 10
        periods.add(len(schedule))
        for step in schedule:
            assert type(step) is tuple and len(step) == len(state)
            for row in step:
                check_row(row, len(state) + 1)
        result = direct(*data)
        assert type(result) is tuple and len(result) == 8
        assert all(type(v) is int and v >= 0 for v in result)
        assert result == generic(*data), (case, seed, ticks)
        assert sum(result[0:6:2]) == sum(state[0:6:2])
        assert sum(result[1:6:2]) == sum(state[1:6:2])
        assert result[4] <= 24 and result[5] <= 15
        assert result[4] * result[5] == 0
        if case < 16:
            for t in (0, 1, len(schedule)-1, len(schedule), len(schedule)+1):
                assert direct(state, schedule, t) == generic(state, schedule, t)
        assert data == generate(seed, ticks)
    assert len(periods) >= 4


if __name__ == "__main__":
    hand_example()
    small_cases()
