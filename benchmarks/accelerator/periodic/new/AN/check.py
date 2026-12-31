"""Verify weekly duty exchanges, accounting and the bound on all horizons."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    for k in range(ticks):
        step = schedule[k % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
    return state


def valid_fields(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def check_roster(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    valid_fields(state, 5)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and len(schedule) == 7
    assert state[3] < state[4] < 2 * state[3]
    yard = set()
    max_gain = 0
    for day, step in enumerate(schedule, 1):
        assert type(step) is tuple and len(step) == 5
        order = {2: (2, 1, 0), 6: (0, 2, 1)}.get(day, (0, 1, 2))
        for row, source in zip(step, order + (3, 4)):
            valid_fields(row, 6)
            assert row[:-1] == tuple(int(j == source) for j in range(5))
            max_gain = max(max_gain, abs(row[-1]))
        mileage = {src: row[-1] for src, row in zip(order, step)}
        train_gain, car_gain = step[3][-1], step[4][-1]
        trunk = car_gain - train_gain
        local = train_gain - trunk
        assert trunk > 0 and local > 0
        assert mileage[0] == mileage[1] > trunk and mileage[2] > local
        yard.add((mileage[0] - trunk, mileage[2] - local))
    assert len(yard) == 1
    # Every linear part is a permutation, so any composition has at most
    # one original coordinate plus one bounded offset per elapsed day.
    assert (1000000 + 10**15 * max_gain).bit_length() <= 64
    main_yard, branch_yard = yard.pop()
    return 2 * main_yard + branch_yard


def hand_check():
    state = (100, 200, 300, 1000, 1600)
    # Day one. The coupled cars each cover 45 and the other car covers 23.
    # The front car and branch car exchange duties after the last trip.
    steps = (
        ((0, 0, 1, 0, 0, 23), (0, 1, 0, 0, 0, 45), (1, 0, 0, 0, 0, 45),
         (0, 0, 0, 1, 0, 60), (0, 0, 0, 0, 1, 100)),
        ((1, 0, 0, 0, 0, 35), (0, 0, 1, 0, 0, 13), (0, 1, 0, 0, 0, 35),
         (0, 0, 0, 1, 0, 40), (0, 0, 0, 0, 1, 70)),
        ((1, 0, 0, 0, 0, 30), (0, 1, 0, 0, 0, 30), (0, 0, 1, 0, 0, 15),
         (0, 0, 0, 1, 0, 37), (0, 0, 0, 0, 1, 62)),
    )
    answers = (
        state,
        (323, 245, 145, 1060, 1700),
        (358, 158, 280, 1100, 1770),
        (388, 188, 295, 1137, 1832),
        (318, 233, 433, 1197, 1932),
    )
    for t, answer in enumerate(answers):
        assert direct(state, steps, t) == answer == simulate(state, steps, t)


def main():
    hand_check()
    rng = Random(45730)
    for _ in range(240):
        seed = rng.randrange(-10**24, 10**24)
        ticks = rng.randrange(85)
        job = generate(seed, ticks)
        assert job == generate(seed, ticks) and job[-1] == ticks
        full = generate(seed, 10**15)
        assert full[:2] == job[:2] and full[2] == 10**15
        yard = check_roster(job)
        answer = direct(*job)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == simulate(*job)
        before = job[0]
        odometer_gain = sum(answer[:3]) - sum(before[:3])
        assert odometer_gain == answer[4] - before[4] + ticks * yard

    for seed in (0, -1, 1, 2):
        for ticks in range(22):
            job = generate(seed, ticks)
            assert direct(*job) == simulate(*job)
        state, schedule, _ = job
        end = direct(state, schedule, 21)
        assert len({end[j] - state[j] for j in range(3)}) == 1
    print("All hand, random, phase and growth checks passed.")


if __name__ == "__main__":
    main()
