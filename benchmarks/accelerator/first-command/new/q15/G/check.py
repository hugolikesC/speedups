"""Independent row evaluation and corner checks for the cart preview."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def literal(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        state = tuple(
            row[-1] + sum(a * x for a, x in zip(row[:-1], state))
            for row in schedule[phase]
        )
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check_vec(vec, size):
    assert type(vec) is tuple and len(vec) == size
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in vec)


def validate(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and job == generate(seed, ticks)
    state, schedule, count = job
    assert type(count) is int and count == ticks
    assert job[:2] == generate(seed, 10**15)[:2]
    check_vec(state, 4)
    assert type(schedule) is tuple and len(schedule) == 8
    for phase in schedule:
        assert type(phase) is tuple and len(phase) == 4
        for row in phase:
            check_vec(row, 5)
    answer = direct(*job)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == literal(*job)
    previous = state
    for i in range(1, 9):
        current = literal(state, schedule, i)
        x, y, speed, distance = current
        assert distance - previous[3] == abs(x - previous[0]) + abs(y - previous[1]) > 0
        assert (speed == 0) == (i in (1, 3, 5, 7))
        previous = current
    assert previous[:3] == state[:3]
    assert literal(state, schedule[::-1], 1) != literal(state, schedule, 1)


def hand():
    # Two tenths on each horizontal half and one on each vertical half.
    # Distances are 12, 2, 2, 12, 12, 2, 2, 12 half millimetres.
    state = (100, -10, 6, 40)
    schedule = (
        ((1,0,4,0,-12), (0,1,0,0,0), (0,0,1,0,-6), (0,0,4,1,-12)),
        ((1,0,0,0,0), (0,1,2,0,2), (0,0,1,0,2), (0,0,2,1,2)),
        ((1,0,0,0,0), (0,1,2,0,-2), (0,0,1,0,-2), (0,0,2,1,-2)),
        ((1,0,-4,0,-12), (0,1,0,0,0), (0,0,1,0,6), (0,0,4,1,12)),
        ((1,0,-4,0,12), (0,1,0,0,0), (0,0,1,0,-6), (0,0,4,1,-12)),
        ((1,0,0,0,0), (0,1,-2,0,-2), (0,0,1,0,2), (0,0,2,1,2)),
        ((1,0,0,0,0), (0,1,-2,0,2), (0,0,1,0,-2), (0,0,2,1,-2)),
        ((1,0,4,0,12), (0,1,0,0,0), (0,0,1,0,6), (0,0,4,1,12)),
    )
    expected = (state, (112,-10,0,52), (112,-8,2,54), (112,-6,0,56),
                (100,-6,6,68), (88,-6,0,80), (88,-8,2,82), (88,-10,0,84),
                (100,-10,6,96), (112,-10,0,108))
    for ticks, answer in enumerate(expected):
        assert direct(state, schedule, ticks) == literal(state, schedule, ticks) == answer


def main():
    hand()
    rng = Random(1742)
    for i in range(240):
        seed = rng.getrandbits(80) - (1 << 79)
        validate(seed, rng.getrandbits(7))
    for ticks in (0, 1, 7, 8, 9, 15, 16, 17):
        validate(0, ticks)
    assert generate(0, 0)[:2] != generate(1, 0)[:2]


if __name__ == "__main__":
    main()
