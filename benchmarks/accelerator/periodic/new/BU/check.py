"""Check the pocket model against the simultaneous affine equations."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def reference(state, schedule, ticks):
    assert 0 <= ticks <= 48
    phase = 0
    for _ in range(ticks):
        state = tuple(row[-1] + sum(c * x for c, x in zip(row[:-1], state))
                      for row in schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def integer_tuple(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    integer_tuple(state, 8)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and 1 <= len(schedule) <= 10
    assert state[3] == sum(state[:3]) + state[4] + state[5]
    assert all(0 < x <= 192 for x in state[:3])
    sides = set()
    for step in schedule:
        assert type(step) is tuple and len(step) == 8
        for i, row in enumerate(step):
            integer_tuple(row, 9)
            # Accumulated totals persist and never feed into one another.
            assert row[3:8] == tuple(int(i == j) for j in range(3, 8))
        assert tuple(row[:3] for row in step[:3]) == ((0, 0, 0), (1, 0, 0), (0, 1, 0))
        assert 0 < step[0][-1] == step[3][-1] <= 192
        assert 0 < step[7][-1] <= 35
        assert step[6][:3] == (step[7][-1],) * 3
        assert (step[4][2], step[5][2]) in ((0, 1), (1, 0))
        sides.add(step[4][2])
    assert sides == {0, 1}


def hand_check():
    state, schedule, _ = generate(0, 0)
    # Inlet doses of 36, 6, 9, 30 and 12 arrive at the end of the
    # intervals. The first 13 seconds therefore charge 72 times 13.
    expected = (
        (24, 30, 18, 72, 0, 0, 630, 27),
        (36, 24, 30, 108, 18, 0, 1566, 40),
        (6, 36, 24, 114, 18, 30, 1836, 43),
        (9, 6, 36, 123, 42, 30, 2100, 47),
        (30, 9, 6, 153, 42, 66, 2661, 58),
        (12, 30, 9, 165, 48, 66, 2886, 63),
        (36, 12, 30, 201, 57, 66, 3549, 76),
    )
    assert len(schedule) == 5
    for ticks, answer in enumerate(expected):
        assert reference(state, schedule, ticks) == answer
        assert direct(state, schedule, ticks) == answer
    assert reference(state, schedule[::-1], 2) != expected[2]


def main():
    hand_check()
    # Cover every combination of layout, two feed settings, rate and travel.
    for seed in range(4 * 3 * 3 * 4 * 3):
        initial = generate(seed, 0)
        validate(initial)
        assert generate(seed, 10**15) == (initial[0], initial[1], 10**15)
        period = len(initial[1])
        assert direct(*generate(seed, period + 1)) == reference(*initial[:2], period + 1)

    rng = Random(8401)
    for _ in range(240):
        seed = rng.randint(-10**30, 10**30)
        ticks = rng.randrange(49)
        job = generate(seed, ticks)
        assert job == generate(seed, ticks) and job[2] == ticks
        validate(job)
        result = direct(*job)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == reference(*job)
        near, middle, far, metered, north, south, exposure, elapsed = result
        assert metered == north + south + near + middle + far
        assert 0 <= exposure - job[0][6] <= ticks * 3 * 192 * 35
        assert 0 <= elapsed - job[0][7] <= ticks * 35


if __name__ == "__main__":
    main()
