"""Check daily linen balances, visit order and the exact scheduled recurrence."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _sunday, _visit, direct, generate


def vector(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in values)


def schema(data, ticks):
    assert type(data) is tuple and len(data) == 3
    state, schedule, count = data
    assert type(count) is int and count == ticks
    vector(state, 7)
    assert type(schedule) is tuple and len(schedule) == 7
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            vector(row, len(state) + 1)
    assert all(day[0][2] == day[3][5] == 1 for day in schedule[:6])
    assert schedule[6][0][2] == schedule[6][3][5] == 0
    assert all(day[6] == schedule[0][6] for day in schedule[1:5])
    assert all(schedule[5][6][i] > schedule[0][6][i] for i in (1, 4, 7))
    assert schedule[6][6] == (0, 0, 0, 0, 0, 0, 1, 0)


def generic(state, schedule, ticks):
    index = 0
    for _ in range(ticks):
        step = schedule[index]
        state = tuple(
            row[-1] + sum(a * b for a, b in zip(row[:-1], state))
            for row in step
        )
        index += 1
        if index == len(schedule):
            index = 0
    return state


def verify(data):
    state, _, _ = data
    answer = direct(*data)
    assert type(answer) is tuple and len(answer) == len(state)
    assert all(type(x) is int and x >= 0 for x in answer)
    assert answer == generic(*data)
    assert sum(answer[:3]) == sum(state[:3])
    assert sum(answer[3:6]) == sum(state[3:6])
    return answer


def hand_example():
    state = (10, 3, 2, 12, 4, 2, 5)
    week = (_visit(2, 4, 25, 10, 100),) * 6 + (_sunday(3, 2),)
    # The first collection costs 100 + 3*25 + 4*10 = 215 cents.
    # Five more at 190 each bring the opening 5 cents to 1170.
    # Sunday adds three king and two twin sets to the bins without a bill.
    # Monday collects five and six sets for another 285 cents.
    assert verify((state, week, 0)) == state
    assert verify((state, week, 1)) == (10, 2, 3, 10, 4, 4, 220)
    assert verify((state, week, 6)) == (11, 2, 2, 10, 4, 4, 1170)
    assert verify((state, week, 7)) == (8, 5, 2, 8, 6, 4, 1170)
    assert verify((state, week, 8)) == (8, 2, 5, 8, 4, 6, 1455)


def check_carryover(week):
    # A single additional opening set must end the week in clean storage.
    # Only sets originally in the bins should change the week's charges.
    zero = (0,) * 7
    base = generic(zero, week, 7)
    for field in range(7):
        unit = tuple(int(i == field) for i in range(7))
        end = generic(unit, week, 7)
        delta = tuple(a - b for a, b in zip(end, base))
        expected = [0] * 7
        if field < 6:
            expected[0 if field < 3 else 3] = 1
        expected[6] = week[0][6][field]
        assert delta == tuple(expected)
        # Carrying this difference through another week cannot magnify it.
        again = generic(delta, week, 7)
        assert tuple(a - b for a, b in zip(again, base)) == delta


def check():
    hand_example()
    rng = Random(37109)
    for _ in range(240):
        seed = rng.randint(-(2**65), 2**65)
        ticks = rng.randrange(46)
        data = generate(seed, ticks)
        schema(data, ticks)
        assert data == generate(seed, ticks)
        assert data[:2] == generate(seed, 0)[:2]
        verify(data)

    for seed in (0, 1, -1, 2**120 + 5):
        long_input = generate(seed, 10**15)
        schema(long_input, 10**15)
        check_carryover(long_input[1])
        for ticks in range(22):
            data = generate(seed, ticks)
            assert data[:2] == long_input[:2]
            verify(data)
    assert generate(0, 0)[0] != generate(1, 0)[0]
    assert generate(0, 0)[1] != generate(1, 0)[1]


if __name__ == "__main__":
    check()
