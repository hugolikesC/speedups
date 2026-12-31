"""Compare simultaneous updates, the direct loop and measured sample totals."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _schedule, direct, generate


def vector(row, size):
    assert type(row) is tuple and len(row) == size
    assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def validate(state, schedule, ticks):
    vector(state, 5)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and 4 <= len(schedule) <= 10
    for step in schedule:
        assert type(step) is tuple and len(step) == 5
        for row in step:
            vector(row, 6)
    channels = tuple(step[1][0] for step in schedule)
    stereo = channels.count(2)
    mono = channels.count(1)
    assert 2 <= stereo <= 5 and 2 <= mono <= 5
    assert channels == (2,) * stereo + (1,) * mono
    rise = schedule[0][0][-1]
    assert 1 <= rise <= 8
    for i, step in enumerate(schedule):
        assert step[0] == (1, 0, 0, 0, 0, rise)
        assert step[1][1:5] == (1, 0, 0, 0)
        assert step[1][-1] in range(0, -8 * channels[i], -channels[i])
        assert (step[3] == step[1]) == (i + 1 in (stereo, len(schedule)))
    frames, count, previous, latest, score = state
    assert count == latest and score == 0
    warmup = sum(frames - (mono - i) * rise + step[1][-1]
                 for i, step in enumerate(schedule[stereo:]))
    assert latest - previous == warmup > 0


def evaluate(state, schedule, ticks):
    for tick in range(ticks):
        step = schedule[tick % len(schedule)]
        state = tuple(row[-1] + sum(x * y for x, y in zip(row, state))
                      for row in step)
    return state


def by_windows(state, schedule, ticks):
    # Accumulate individual samples in each gate instead of subtracting
    # counter readings to recover the two completed windows.
    frames, count, previous, latest, score = state
    rise = schedule[0][0][-1]
    stereo = sum(step[1][0] == 2 for step in schedule)
    mono = len(schedule) - stereo
    ends = [previous, latest]
    totals = [latest - previous]
    window = []
    for i in range(ticks):
        channel, _, _, _, _, adjustment = schedule[i % len(schedule)][1]
        window.append(channel * (frames + i * rise) + adjustment)
        if len(window) == (stereo if channel == 2 else mono):
            totals.append(sum(window))
            ends.append(ends[-1] + totals[-1])
            window.clear()
            a, b = totals[-2:]
            if channel == 2:
                a, b = b, a
            score += mono * a - stereo * b
    return frames + ticks * rise, ends[-1] + sum(window), ends[-2], ends[-1], score


def verify(state, schedule, ticks, hand=None):
    assert ticks <= 120
    validate(state, schedule, ticks)
    actual = direct(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == evaluate(state, schedule, ticks) == by_windows(state, schedule, ticks)
    if hand is not None:
        assert actual == hand


def main():
    # The warm-up yields 21 samples. The next three gates contribute
    # 40, 36 and 60, so the reported contrasts are 78, 48 and 108.
    schedule = _schedule(2, 3, 1, (1, 0, 2, 1, 0))
    state = (10, 121, 100, 121, 0)
    for ticks, expected in (
        (0, state),
        (1, (11, 139, 100, 121, 0)),
        (2, (12, 161, 121, 161, 78)),
        (5, (15, 197, 161, 197, 126)),
        (6, (16, 225, 161, 197, 126)),
        (7, (17, 257, 197, 257, 234)),
    ):
        verify(state, schedule, ticks, expected)

    rng = Random(329146)
    for _ in range(260):
        seed = rng.randint(-(2**95), 2**95)
        ticks = rng.randrange(121)
        job = generate(seed, ticks)
        assert type(job) is tuple and job[2] == ticks
        assert job == generate(seed, ticks)
        assert generate(seed, 10**15) == (job[0], job[1], 10**15)
        verify(*job)
    for seed in (0, 1, -1, 42, -(2**100 + 21)):
        for ticks in range(21):
            verify(*generate(seed, ticks))


if __name__ == "__main__":
    main()
