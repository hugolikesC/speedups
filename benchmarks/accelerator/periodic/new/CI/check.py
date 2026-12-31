"""Cross-check simultaneous updates and individual vehicle reservations."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def literal(state, schedule, ticks):
    assert ticks <= 96
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
    return state


def reservations(state, schedule, ticks):
    assert ticks <= 96
    one, two, departed, occupied, free = state
    active = [1] * one + [2] * two
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        vans, trucks, trailers = step[2][-1], step[0][-1], step[1][-1]
        capacity = step[3][-1] + step[4][-1]
        assert capacity in (150, 165, 180, 195)
        active.extend([1] * vans + [2] * trucks + [3] * trailers)
        assert len(active) * 15 <= capacity
        occupied += len(active) * 15
        free += capacity - len(active) * 15
        departed += active.count(1)
        active = [remaining - 1 for remaining in active if remaining > 1]
    return active.count(1), active.count(2), departed, occupied, free


def integers(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in values)


def verify(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3
    state, schedule, n = job
    assert type(n) is int and n == ticks
    integers(state, 5)
    assert type(schedule) is tuple and len(schedule) == 8
    for step in schedule:
        assert type(step) is tuple and len(step) == 5
        for row in step:
            integers(row, 6)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    answer = direct(*job)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == literal(*job) == reservations(*job)
    assert generate(seed, ticks) == job
    assert answer[3] + answer[4] == n * (schedule[0][3][-1] + schedule[0][4][-1])

    # At a full period boundary, carry-in and carry-out balance.
    closed = direct(state, schedule, len(schedule))
    assert closed[:2] == state[:2]
    assert closed[2] == sum(s[2][-1] + s[0][-1] + s[1][-1] for s in schedule)
    assert closed[3] == 15 * sum(s[2][-1] + 2 * s[0][-1] + 3 * s[1][-1] for s in schedule)


def hand_example():
    # Two vehicles carry in. Two vans and two trucks start, so six of
    # ten bays are busy for the first quarter hour. Three routes leave.
    expected = (
        (1, 1, 0, 0, 0),
        (3, 0, 3, 90, 60),
        (1, 0, 8, 180, 120),
        (2, 1, 10, 255, 195),
        (3, 0, 14, 360, 240),
        (1, 0, 18, 435, 315),
        (2, 1, 20, 510, 390),
        (2, 0, 24, 600, 450),
        (1, 1, 27, 675, 525),
        (3, 0, 30, 765, 585),
    )
    for ticks, answer in enumerate(expected):
        job = generate(0, ticks)
        assert direct(*job) == literal(*job) == reservations(*job) == answer


if __name__ == "__main__":
    hand_example()
    rng = Random(406213)
    for _ in range(240):
        verify(rng.randrange(-(1 << 90), 1 << 90), rng.randrange(97))
    for seed in (-1, 0, 1, 65535, 262143):
        for ticks in (0, 1, 7, 8, 9, 16, 17):
            verify(seed, ticks)
    print("Hand example, 240 random cases and 35 boundary cases passed.")
