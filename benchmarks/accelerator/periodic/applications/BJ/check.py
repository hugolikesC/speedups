"""Check the daily loop against simultaneous affine updates and a hand ledger."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _day, direct, generate


def validate(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3 and job == generate(seed, ticks)
    state, schedule, horizon = job
    assert type(horizon) is int and horizon == ticks and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 6
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 7
    for day in schedule:
        assert type(day) is tuple and len(day) == len(state)
        for row in day:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert (state, schedule) == generate(seed, 0)[:2]
    deliveries = tuple(day[0][-1] for day in schedule)
    mon, tue, wed, thu, fri, sat, sun = (day[2][-1] for day in schedule)
    assert deliveries == (0, wed + thu, 0, fri + sat + sun, 0, 0, mon + tue)
    assert state == (mon + tue, state[1], sun, 0, 0, 0)
    assert min(mon, tue, wed, thu, fri, sat, sun, state[1]) > 0
    return job


def generic(state, schedule, ticks):
    position = 0
    reserve = state[1]
    for _ in range(ticks):
        step = schedule[position]
        updated = tuple(row[-1] + sum(c * x for c, x in zip(row[:-1], state)) for row in step)
        dock, shelf, staged, received, sent, nights = updated
        assert shelf >= reserve and dock >= 0 and staged >= 0
        assert sent - state[4] == state[2] and received - state[3] == dock
        assert nights - state[5] == sum(updated[:3])
        assert sum(updated[:3]) - sum(state[:3]) == dock - state[2]
        state = updated
        position += 1
        if position == len(schedule):
            position = 0
    return state


def hand_ledger():
    # Sunday left ten cartons on the dock and one ready to dispatch.
    plan = ((0, 4), (8, 6), (0, 3), (7, 5), (0, 2), (0, 4), (10, 1))
    week = tuple(_day(a, p) for a, p in plan)
    balances = (
        (10, 20, 1, 0, 0, 0),
        (0, 26, 4, 0, 1, 30),
        (8, 20, 6, 8, 5, 64),
        (0, 25, 3, 8, 11, 92),
        (7, 20, 5, 15, 14, 124),
        (0, 25, 2, 15, 19, 151),
        (0, 21, 4, 15, 21, 176),
        (10, 20, 1, 25, 25, 207),
        (0, 26, 4, 25, 26, 237),
    )
    for ticks, expected in enumerate(balances):
        assert direct(balances[0], week, ticks) == expected
        assert generic(balances[0], week, ticks) == expected


def check():
    hand_ledger()
    rng = Random(5107)
    for _ in range(256):
        seed = rng.randint(-(2**64), 2**64)
        ticks = rng.randrange(43)
        job = validate(seed, ticks)
        result = direct(*job)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == generic(*job)
        state, schedule, _ = job
        week = direct(state, schedule, 7)
        assert week[:3] == state[:3]
        assert week[3] == week[4] == sum(day[2][-1] for day in schedule)
    for seed in (0, -1, 2**140 + 17):
        validate(seed, 10**15)


if __name__ == "__main__":
    check()
    print("Hand ledger, 256 random simulations and horizon checks passed")
