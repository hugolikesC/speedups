"""Check exact frame and subtitle updates against a simultaneous simulator."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    index = 0
    for _ in range(ticks):
        step = schedule[index]
        state = tuple(
            row[-1] + sum(row[j] * old for j, old in enumerate(state))
            for row in step
        )
        index += 1
        if index == len(schedule):
            index = 0
    return state


def validate(state, schedule):
    assert type(state) is tuple and len(state) == 4
    assert type(schedule) is tuple and 1 <= len(schedule) <= 10
    assert all(type(v) is int and abs(v) <= 1000000 for v in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)

    frame_ticks = schedule[0][2][0]
    refresh_ticks = schedule[0][3][1]
    delay = schedule[0][2][-1] - frame_ticks
    assert frame_ticks in (3750, 3600, 3000)
    assert refresh_ticks in (1500, 1200, 1000)
    assert -5760 <= delay <= 5670
    holds = []
    for advance, display, subtitle, error in schedule:
        assert advance == (1, 0, 0, 0, 1)
        assert display[:4] == (0, 1, 0, 0) and 2 <= display[-1] <= 4
        assert subtitle == (frame_ticks, 0, 0, 0, frame_ticks + delay)
        assert error == (0, refresh_ticks, -1, 1, 0)
        holds.append(display[-1])
    assert len(set(holds)) > 1
    assert sum(holds) * refresh_ticks == len(holds) * frame_ticks
    frame, refresh, subtitle, error = state
    assert frame * frame_ticks == refresh * refresh_ticks == subtitle - delay
    assert error == 0
    return frame_ticks, refresh_ticks


def hand_check():
    # At 24 fps on 60 Hz, a one millisecond delay is 90 clock ticks.
    # The first two frame errors are -90 and 3000 - 3840.
    state = (0, 0, 90, 0)
    schedule = (
        ((1, 0, 0, 0, 1), (0, 1, 0, 0, 2), (3750, 0, 0, 0, 3840), (0, 1500, -1, 1, 0)),
        ((1, 0, 0, 0, 1), (0, 1, 0, 0, 3), (3750, 0, 0, 0, 3840), (0, 1500, -1, 1, 0)),
    )
    expected = (state, (1, 2, 3840, -90), (2, 5, 7590, -930),
                (3, 7, 11340, -1020), (4, 10, 15090, -1860))
    for ticks, answer in enumerate(expected):
        assert direct(state, schedule, ticks) == simulate(state, schedule, ticks) == answer
    # Three refreshes first changes the second error to 4500 - 3840.
    reversed_steps = schedule[::-1]
    assert direct(state, reversed_steps, 2) == (2, 5, 7590, 570)
    assert simulate(state, reversed_steps, 2) == (2, 5, 7590, 570)


def growth_bound():
    # Valid also for zero and unit initial vectors. Subtracting the zero
    # vector's output from a unit vector's output bounds each linear column.
    horizon = 10**15
    frame_limit = 1000000 + horizon
    refresh_limit = 1000000 + 4 * horizon
    subtitle_limit = 3750 * frame_limit + 5760
    error_limit = 1000000 + horizon * (1500 * refresh_limit + subtitle_limit)
    assert (2 * error_limit).bit_length() < 128


def main():
    hand_check()
    growth_bound()
    rng = Random(6318)
    profiles = set()
    for _ in range(240):
        seed = rng.randint(-(1 << 88), 1 << 88)
        ticks = rng.randint(0, 72)
        job = generate(seed, ticks)
        assert type(job) is tuple and len(job) == 3
        state, schedule, length = job
        assert type(length) is int and length == ticks
        profiles.add(validate(state, schedule))
        actual = direct(*job)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == simulate(*job), (seed, ticks)
        assert generate(seed, ticks) == job
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        assert direct(state, schedule, 0) == state
        period = len(schedule)
        for stop in (period - 1, period, period + 1):
            assert direct(state, schedule, stop) == simulate(state, schedule, stop)
        once = simulate(state, schedule, period)
        twice = simulate(once, schedule, period)
        assert all(end - mid == mid - start for start, mid, end in zip(state, once, twice))
    for seed in (0, -1, 1, 1 << 511, -(1 << 512) + 31):
        state, schedule, ticks = generate(seed, 0)
        validate(state, schedule)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        assert ticks == 0 and direct(state, schedule, ticks) == state
    assert profiles == {(3750, 1500), (3600, 1500), (3750, 1000), (3000, 1200)}
    print("Passed 240 random jobs, cadence boundaries, hand calculations and growth bounds.")


if __name__ == "__main__":
    main()
