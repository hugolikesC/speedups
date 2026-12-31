"""Simultaneous-row oracle and physical checks for the two-lane belt."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def apply_step(state, step):
    return tuple(row[-1] + sum(row[i]*state[i] for i in range(len(state))) for row in step)


def verify(state, schedule, ticks):
    expected = state
    phase = 0
    for _ in range(ticks):
        expected = apply_step(expected, schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    result = direct(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, (state, schedule, ticks, result, expected)
    return result


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, horizon = job
    assert type(horizon) is int and horizon == ticks and 0 <= horizon <= 10**15
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 4 <= len(schedule) <= 10
    for step in schedule:
        assert type(step) is tuple and len(step) == 5
        for row in step:
            assert type(row) is tuple and len(row) == 6
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

    # Check physical clearances at changeover and through the recipe seam.
    before = state
    packed = [0, 0, 0]
    for step in schedule + schedule:
        after = apply_step(before, step)
        assert 0 < after[0] - before[0] <= 330
        changed = [i for i in (1, 2) if after[i] != before[i]]
        assert len(changed) == 1
        lane = changed[0]
        other = 3 - lane
        assert after[other + 2] == before[other + 2]
        gap = after[0] - before[lane]
        assert gap >= 8 and after[lane + 2] - before[lane + 2] == gap
        length = after[lane] - after[0]
        assert length in range(100, 301, 20)
        packed[lane] += length
        assert after[lane] - state[lane] == packed[lane] + after[lane + 2] - state[lane + 2]
        before = after
    assert packed[1] and packed[2]


def hand_check():
    # A new left start at 1195 leaves 255 mm after edge 940.
    # The third carton follows the second in the right lane by 15 mm.
    state = (1000, 940, 970, 50, 20)
    schedule = (
        ((1, 0, 0, 0, 0, 195), (1, 0, 0, 0, 0, 355), (0, 0, 1, 0, 0, 0),
         (1, -1, 0, 1, 0, 195), (0, 0, 0, 0, 1, 0)),
        ((1, 0, 0, 0, 0, 110), (0, 1, 0, 0, 0, 0), (1, 0, 0, 0, 0, 310),
         (0, 0, 0, 1, 0, 0), (1, 0, -1, 0, 1, 110)),
        ((1, 0, 0, 0, 0, 215), (0, 1, 0, 0, 0, 0), (1, 0, 0, 0, 0, 315),
         (0, 0, 0, 1, 0, 0), (1, 0, -1, 0, 1, 215)),
        ((1, 0, 0, 0, 0, 130), (1, 0, 0, 0, 0, 310), (0, 0, 1, 0, 0, 0),
         (1, -1, 0, 1, 0, 130), (0, 0, 0, 0, 1, 0)),
    )
    answers = (state, (1195, 1355, 970, 305, 20), (1305, 1355, 1505, 305, 355),
               (1520, 1355, 1620, 305, 370), (1650, 1830, 1620, 600, 370),
               (1845, 2005, 1620, 615, 370), (1955, 2005, 2155, 615, 705))
    for ticks, expected in enumerate(answers):
        assert verify(state, schedule, ticks) == expected
    assert verify(state, schedule[1:] + schedule[:1], 1) == (1110, 940, 1310, 50, 160)


def main():
    hand_check()
    rng = Random(323771)
    seeds = [0, -1, 1 << 512] + [rng.randint(-(1 << 96), 1 << 96) for _ in range(256)]
    seen = set()
    for seed in seeds:
        ticks = rng.randint(0, 50)
        job = generate(seed, ticks)
        validate(job, ticks)
        state, schedule, _ = job
        assert generate(seed, ticks) == job
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        verify(*job)
        n = len(schedule)
        if n not in seen:
            seen.add(n)
            for t in (0, 1, n - 1, n, n + 1, 2*n, 2*n + 1):
                verify(state, schedule, t)
            prefix = verify(state, schedule, n - 1)
            rotated = schedule[-1:] + schedule[:-1]
            assert verify(prefix, rotated, n + 2) == verify(state, schedule, 2*n + 1)
    assert seen == set(range(4, 11))
    print("Verified hand answers, schedule boundaries and 256 random jobs.")


if __name__ == "__main__":
    main()
