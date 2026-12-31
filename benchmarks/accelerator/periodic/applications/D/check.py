"""Independent simultaneous updates and mailroom accounting checks."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _day, direct, generate


def generic(state, schedule, ticks):
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * v for j, v in enumerate(state))
                      for row in step)
    return state


def shape(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, horizon = job
    assert type(horizon) is int and horizon == ticks
    assert type(state) is tuple and len(state) == 6
    assert all(type(x) is int and 0 <= x <= 10**6 for x in state)
    assert type(schedule) is tuple and len(schedule) == 5
    assert tuple(step[4][2] for step in schedule) == (0, 1, 0, 0, 1)
    assert state[1] >= state[0] and state[3] >= state[2] and state[5] >= state[4]
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)
        assert step[1][-1] >= step[0][-1] > 0 and step[3][-1] >= step[2][-1] > 0


def hand_example():
    initial = (4, 6, 2, 7, 10, 19)
    week = (_day((3, 5, 1, 4), 0), _day((2, 2, 4, 10), 1),
            _day((6, 8, 2, 5), 0), _day((1, 2, 3, 8), 0), _day((5, 7, 2, 6), 1))
    # Tuesday adds five internal pages, eleven pages of contents and three
    # routing sheets to Monday's 25. Tuesday's new packets stay in the tray.
    expected = (initial, (3, 5, 3, 11, 14, 25), (2, 2, 4, 10, 20, 44),
                (6, 8, 6, 15, 22, 46), (1, 2, 9, 23, 28, 54),
                (5, 7, 2, 6, 38, 88), (3, 5, 3, 10, 43, 95), (2, 2, 4, 10, 49, 113))
    for t, result in enumerate(expected):
        assert direct(initial, week, t) == result
        assert generic(initial, week, t) == result


def totals(state):
    # Reserve one future routing sheet for every packet in the tray.
    letters, letter_pages, packets, contents, sent, pages = state
    return sent + letters + packets, pages + letter_pages + contents + packets


def verify(seed, ticks):
    job = generate(seed, ticks)
    shape(job, ticks)
    assert job == generate(seed, ticks)
    state, week, _ = job
    assert generate(seed, 10**15) == (state, week, 10**15)
    answer = direct(*job)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == generic(*job), (seed, ticks, answer)
    pieces, pages = totals(state)
    for t in range(ticks):
        day = week[t % 5]
        pieces += day[0][-1] + day[2][-1]
        pages += day[1][-1] + day[2][-1] + day[3][-1]
    assert totals(answer) == (pieces, pages)


if __name__ == "__main__":
    hand_example()
    for seed in (0, 1, -37, 2**255 + 53, -(10**95 + 17)):
        for ticks in (0, 1, 2, 4, 5, 6, 7, 9, 10, 11):
            verify(seed, ticks)
    rng = Random(30515)
    for _ in range(256):
        verify(rng.randrange(-10**12, 10**12), rng.randrange(52))
    print("Passed hand calculations, 50 boundary cases and 256 random cases")
