"""Check the specialized timetable walk against simultaneous affine steps."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        updated = []
        for row in schedule[phase]:
            value = row[-1]
            for j, field in enumerate(state):
                value += row[j] * field
            updated.append(value)
        state = tuple(updated)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def ints(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(value) is int and abs(value) <= 1_000_000 for value in values)


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, count = job
    assert type(count) is int and count == ticks and 0 <= count <= 10**15
    ints(state, 4)
    assert state[2:] == (0, 0)
    assert type(schedule) is tuple and len(schedule) in (4, 6, 8, 10)
    spacing = schedule[0][1][-1]
    assert spacing in (360, 420, 480, 540)
    drift = 0
    bound = 0
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            ints(row, len(state) + 1)
        old, new, total, weighted = step
        assert old[:-1] == (1, 0, 0, 0) and old[-1] > 0
        assert new == (0, 1, 0, 0, spacing)
        delta = spacing - old[-1]
        assert 30 <= abs(delta) <= 100
        assert (delta < 0) == (i % 2 == 0)
        assert total == (-1, 1, 1, 0, delta)
        riders = weighted[1]
        assert 75 <= riders <= 282
        assert weighted == (-riders, riders, 0, 1, riders * delta)
        drift += delta
        bound = max(bound, abs(drift))
    assert drift == 0
    # A complete pattern leaves no relative drift. This also bounds each
    # composed coefficient by considering initial differences of zero and one.
    n = 10**15
    assert (1_000_000 + 640 * n).bit_length() <= 64
    assert (282 * (bound + abs(state[1] - state[0]) + 1) * n).bit_length() <= 80


def hand():
    start = (1000, 1010, 0, 0)
    regular = (0, 1, 0, 0, 360)
    steps = (
        ((1, 0, 0, 0, 400), regular, (-1, 1, 1, 0, -40), (-120, 120, 0, 1, -4800)),
        ((1, 0, 0, 0, 320), regular, (-1, 1, 1, 0, 40), (-80, 80, 0, 1, 3200)),
        ((1, 0, 0, 0, 420), regular, (-1, 1, 1, 0, -60), (-150, 150, 0, 1, -9000)),
        ((1, 0, 0, 0, 300), regular, (-1, 1, 1, 0, 60), (-60, 60, 0, 1, 3600)),
    )
    # The first four shifts are -30, 10, -50 and 10 seconds.
    answers = (start, (1400, 1370, -30, -3600), (1720, 1730, -20, -2800),
               (2140, 2090, -70, -10300), (2440, 2450, -60, -9700),
               (2840, 2810, -90, -13300))
    for ticks, expected in enumerate(answers):
        assert evaluate(start, steps, ticks) == direct(start, steps, ticks) == expected
    assert evaluate(start, steps[::-1], 4) != answers[4]


def main():
    hand()
    rng = Random(39218)
    periods = set()
    for _ in range(256):
        seed = rng.randint(-(1 << 80), 1 << 80)
        ticks = rng.randint(0, 90)
        job = generate(seed, ticks)
        validate(job, ticks)
        state, schedule, _ = job
        size = len(schedule)
        periods.add(size)
        assert generate(seed, ticks) == job
        for horizon in (0, 1, 10**15 - 1, 10**15):
            assert generate(seed, horizon) == (state, schedule, horizon)
        for count in (0, 1, size - 1, size, size + 1, ticks):
            result = direct(state, schedule, count)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == evaluate(state, schedule, count), (seed, count)
        after = direct(state, schedule, size)
        assert after[1] - after[0] == state[1] - state[0]
        assert direct(after, schedule, ticks) == evaluate(state, schedule, size + ticks)
    assert periods == {4, 6, 8, 10}
    print("All hand checks and 256 random schedules passed")


if __name__ == "__main__":
    main()
