"""Independent row evaluation and checks of frame accounting."""

from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        result = []
        for row in schedule[phase]:
            value = row[-1]
            for j in range(len(state)):
                value += row[j] * state[j]
            result.append(value)
        state = tuple(result)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def hand_check():
    # Countdown 150 frames, then a 120-frame title with a 9-frame dissolve.
    # Add clips of 600, 480 and 90 frames with overlaps of 18, 12 and 0.
    def phase(shift, advance):
        return ((0, 0, 1, 0, 0, shift), (0, 0, 1, 0, 0, 0),
                (0, 0, 1, 0, 0, advance), (-1, 0, 1, 1, 0, 0),
                (0, -1, 1, 0, 1, shift))

    steps = (phase(-18, 582), phase(-12, 468), phase(0, 90))
    expected = (
        (141, 150, 261, 150, 141),
        (243, 261, 843, 270, 234),
        (831, 843, 1311, 870, 804),
        (1311, 1311, 1401, 1350, 1272),
        (1383, 1401, 1983, 1440, 1344),
        (1971, 1983, 2451, 2040, 1914),
    )
    for ticks, result in enumerate(expected):
        assert direct(expected[0], steps, ticks) == result
        assert evaluate(expected[0], steps, ticks) == result
    assert direct(expected[0], steps[::-1], 3) != expected[3]


def inputs(vector, width):
    assert type(vector) is tuple and len(vector) == width
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in vector)


def validate(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3
    state, schedule, length = job
    assert type(length) is int and length == ticks
    assert generate(seed, ticks) == job
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    inputs(state, 5)
    assert type(schedule) is tuple and 3 <= len(schedule) <= 6
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == 5
        for row in step:
            inputs(row, 6)
        overlap = -step[0][-1]
        frames = step[2][-1] + overlap
        if i < len(schedule) - 2:
            assert 600 <= frames <= 1545 and 6 <= overlap <= 21
        elif i == len(schedule) - 2:
            assert 360 <= frames <= 810 and 9 <= overlap <= 24
        else:
            assert 90 <= frames <= 180 and overlap == 0

    # Audit one full loop and the transition from the ID back to a report.
    before = state
    for step in schedule + schedule[:1]:
        s, clear, end, raw, solo = before
        after = evaluate(before, (step,), 1)
        start, full, elapsed, footage, clean = after
        assert s <= clear < start <= end == full < elapsed
        assert footage - raw == end - s and clean - solo == start - clear
        before = after

    got = direct(*job)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == evaluate(*job), (seed, ticks)
    return len(schedule)


if __name__ == "__main__":
    hand_check()
    rng = Random(320931)
    seen = set()
    for _ in range(240):
        seed = rng.randint(-(1 << 80), 1 << 80)
        seen.add(validate(seed, rng.randint(0, 85)))
    assert seen == {3, 4, 5, 6}
    for seed in (0, -1, 1, 2**400 + 79):
        duration = validate(seed, 0)
        for ticks in (1, duration - 1, duration, duration + 1, 3 * duration):
            validate(seed, ticks)
    print("Passed hand calculations, 240 random jobs and complete and partial periods.")
