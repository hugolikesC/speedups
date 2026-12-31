"""Small simultaneous updates and independent checks of the duty roster."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _day, direct, generate


def simulate(state, schedule, ticks):
    for t in range(ticks):
        output = []
        for row in schedule[t % len(schedule)]:
            total = row[-1]
            for j in range(len(state)):
                total += row[j] * state[j]
            output.append(total)
        state = tuple(output)
    return state


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, week, horizon = job
    assert type(horizon) is int and horizon == ticks
    assert type(state) is tuple and len(state) == 8
    assert all(type(x) is int and 0 < x <= 10**6 for x in state)
    assert type(week) is tuple and len(week) == 7
    for day, step in enumerate(week):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)
        early, late, night = step[5][0], step[6][1], step[7][2]
        minimum = 8 if day in (4, 5) else 7
        assert early in (minimum, minimum + 1) and late in (minimum, minimum + 1)
        assert early + late + night == 24


def hand_example():
    initial = (6, 5, 4, 7, 100, 200, 300, 400)
    week = (_day(8, 7), _day(7, 8), _day(8, 8), _day(7, 7),
            _day(9, 8), _day(8, 9), _day(8, 7))
    # Monday's early crew adds 6*8 + 1 to 100, then moves to late.
    # Tuesday it adds 6*8 + 1 again, then moves to night.
    answers = (
        initial,
        (7, 6, 5, 4, 400, 149, 236, 337),
        (4, 7, 6, 5, 337, 450, 198, 282),
        (5, 4, 7, 6, 282, 370, 507, 247),
        (6, 5, 4, 7, 247, 318, 399, 578),
    )
    for t, answer in enumerate(answers):
        assert simulate(initial, week, t) == answer
        assert direct(initial, week, t) == answer
    assert direct(initial, week, 8) == simulate(initial, week, 8)
    assert direct(initial, week, 8) != simulate(initial, week[::-1], 8)


def verify(seed, ticks):
    job = generate(seed, ticks)
    validate(job, ticks)
    assert job == generate(seed, ticks)
    state, week, _ = job
    assert generate(seed, 10**15) == (state, week, 10**15)
    answer = direct(*job)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == simulate(*job), (seed, ticks, answer)
    assert sorted(answer[:4]) == sorted(state[:4])

    # Each crew visits every weekday in all four positions over 28 days.
    # It works 7*24 hours per person and pays for 21 handovers.
    month = state[:4] + tuple(h + size * 168 + 21 for size, h in zip(state[:4], state[4:]))
    assert direct(state, week, 28) == month
    assert simulate(state, week, 28) == month


if __name__ == "__main__":
    hand_example()
    for seed in (0, 1, -21, 2**129 + 5, -(10**80 + 9)):
        for ticks in (0, 1, 3, 4, 6, 7, 8, 27, 28, 29):
            verify(seed, ticks)
    rng = Random(32501)
    for _ in range(240):
        verify(rng.randrange(-10**15, 10**15), rng.randrange(72))
    print("Passed hand example, 50 boundary cases, 240 random cases and four-week identities")
