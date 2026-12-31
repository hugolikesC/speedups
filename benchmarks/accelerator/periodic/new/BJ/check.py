"""Validate the schedule format, order and exact console readings."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _minute, direct, generate


def validate(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3 and job == generate(seed, ticks)
    state, schedule, duration = job
    assert type(duration) is int and duration == ticks and 0 <= duration <= 10**15
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 6
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1_000_000 for c in row)
    assert generate(seed, 0)[:2] == (state, schedule)

    levels = []
    loads = []
    level = 0
    for step in schedule:
        level += step[0][-1]
        levels.append(level)
        twice = step[3][0]
        assert twice > 0 and twice % 2 == 0
        loads.append(twice // 2)
    rise, burst = levels[:2]
    easy, climb = loads[-1], loads[1]
    assert 7 <= rise <= 10 and 19 <= burst <= 22
    assert levels == [rise, burst, 3, rise + 3, burst + 4, 0]
    assert 25 <= easy <= 32 and 20 <= climb - easy <= 27
    assert loads == [easy + 9, climb, easy + 2, climb + 5, easy + 10, easy]
    rpm = state[0]
    assert 56 <= rpm <= 71
    assert state == (rpm, 4 * rpm, 4 * rpm * easy, 2 * rpm * easy, 4 * rpm * easy)
    return job


def generic(state, schedule, ticks):
    pos = 0
    for _ in range(ticks):
        step = schedule[pos]
        after = tuple(row[-1] + sum(row[j] * x for j, x in enumerate(state)) for row in step)
        assert after[1] - state[1] == state[0] + after[0]
        assert after[2] - state[2] == after[3]
        assert after[4] == state[3] + after[3]
        state = after
        pos += 1
        if pos == len(schedule):
            pos = 0
    return state


def hand_trace():
    # Two warm-up minutes at 60 RPM with a load of 30 joules per half-turn.
    # Minute one adds 128 half-turns and 4992 joules. Minute two adds 7400 J.
    plan = ((8, 39), (12, 50), (-17, 32), (8, 55), (13, 40), (-24, 30))
    schedule = tuple(_minute(c, r) for c, r in plan)
    readings = (
        (60, 240, 7200, 3600, 7200),
        (68, 368, 12192, 4992, 8592),
        (80, 516, 19592, 7400, 12392),
        (63, 659, 24168, 4576, 11976),
        (71, 793, 31538, 7370, 11946),
        (84, 948, 37738, 6200, 13570),
        (60, 1092, 42058, 4320, 10520),
        (68, 1220, 47050, 4992, 9312),
    )
    for ticks, expected in enumerate(readings):
        assert direct(readings[0], schedule, ticks) == expected
        assert generic(readings[0], schedule, ticks) == expected


def check():
    hand_trace()
    rng = Random(8361)
    for _ in range(256):
        job = validate(rng.randint(-10**12, 10**12), rng.randrange(49))
        result = direct(*job)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == generic(*job)
    for seed in (0, -7, 2**91 + 123):
        validate(seed, 10**15)
        validate(seed, 10**15 - 1)


if __name__ == "__main__":
    check()
    print("All checks passed")
