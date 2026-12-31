"""Validate the printer schedule against a simultaneous affine simulator."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 80
    phase = 0
    for _ in range(ticks):
        updated = []
        for row in schedule[phase]:
            total = row[-1]
            for j in range(len(state)):
                total += row[j] * state[j]
            updated.append(total)
        state = tuple(updated)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def schema(state, schedule):
    assert type(state) is tuple and len(state) == 7
    assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 3 <= len(schedule) <= 8
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert step[4:6] == schedule[0][4:6]
        assert step[6][-1] == schedule[0][6][-1]
        assert step[0][-1] > step[1][-1] > 0
    # The last printing phase registers the first batch for the next pass.
    assert state[0] - state[2] == schedule[-1][0][-1]
    assert state[1] - state[3] == schedule[-1][1][-1]


def compare(state, schedule, ticks):
    answer = direct(state, schedule, ticks)
    assert type(answer) is tuple and len(answer) == 7
    assert all(type(v) is int for v in answer)
    assert answer == simulate(state, schedule, ticks)
    phase = schedule[(ticks - 1) % len(schedule)]
    assert (answer[0] - answer[2], answer[1] - answer[3]) == (phase[0][-1], phase[1][-1])
    extra = schedule[0][5][-1] - schedule[0][4][-1]
    assert answer[5] - answer[4] == state[5] - state[4] + ticks * extra


def hand_example():
    # First batch prints eight items, two cartons and one proof. It feeds
    # 550 mm, travels 560 mm and adds 56,000 + 40,000 + 4,000 fired dots.
    first = (
        (1, 0, 0, 0, 0, 0, 0, 6),
        (0, 1, 0, 0, 0, 0, 0, 1),
        (1, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0),
        (50, 50, -50, -50, 1, 0, 0, 50),
        (50, 50, -50, -50, 0, 1, 0, 60),
        (7000, 20000, -7000, -20000, 0, 0, 1, 4000),
    )
    second = (
        (1, 0, 0, 0, 0, 0, 0, 8),
        (0, 1, 0, 0, 0, 0, 0, 2),
        *first[2:6],
        (10000, 25000, -10000, -25000, 0, 0, 1, 4000),
    )
    start = (11, 4, 3, 2, 300, 310, 65000)
    expected = (
        start,
        (17, 5, 11, 4, 850, 870, 165000),
        (25, 7, 17, 5, 1250, 1280, 254000),
        (31, 8, 25, 7, 1800, 1840, 354000),
    )
    for ticks, target in enumerate(expected):
        assert simulate(start, (first, second), ticks) == target
        assert direct(start, (first, second), ticks) == target


def main():
    hand_example()
    rng = Random(932541)
    for trial in range(256):
        seed = rng.randint(-(1 << 85), 1 << 85)
        ticks = rng.randint(0, 80)
        job = generate(seed, ticks)
        assert type(job) is tuple and len(job) == 3
        state, schedule, horizon = job
        assert type(horizon) is int and horizon == ticks
        assert generate(seed, ticks) == job
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        schema(state, schedule)
        compare(*job)
        if trial < 12:
            p = len(schedule)
            for stop in (0, 1, p - 1, p, p + 1, 2 * p + 1):
                compare(state, schedule, stop)
    print("Passed 256 random jobs, 72 phase boundaries and four hand answers.")


if __name__ == "__main__":
    main()
