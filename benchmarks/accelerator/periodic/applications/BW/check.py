"""Check the capture ring against literal simultaneous affine updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def literal(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        previous = state
        state = tuple(row[-1] + sum(row[j] * previous[j] for j in range(len(previous)))
                      for row in step)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def validate(job, horizon):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and ticks == horizon and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 7
    assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
    assert all(1 <= x <= 32768 for x in state[:5])
    assert type(schedule) is tuple and len(schedule) in (4, 6, 8)
    for phase, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
        assert 1 <= step[0][-1] <= 32768
        reads = step[5]
        assert reads[0] == reads[1] and reads[2] == reads[3] == reads[4]
        assert sum(reads[:5]) <= 17
        if phase < len(schedule) // 2:
            assert reads[2] == 1 and 3 <= reads[0] - reads[2] <= 6
        else:
            assert reads[2] == 2 and 1 <= reads[0] - reads[2] <= 2


def verify(state, schedule, ticks):
    result = direct(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == literal(state, schedule, ticks), (state, schedule, ticks, result)
    assert result[5] <= state[5] + ticks * 17 * 32768
    assert result[6] <= state[6] + ticks * 32768
    return result


def example():
    # Four short replays plus one full pass read 4*3 + 15 = 27 blocks.
    # Archival reads five blocks from the oldest slot before overwrite.
    initial = (1, 2, 3, 4, 5, 10, 20)
    shift = ((1, 0, 0, 0, 0, 0, 0, 0),
             (0, 1, 0, 0, 0, 0, 0, 0),
             (0, 0, 1, 0, 0, 0, 0, 0),
             (0, 0, 0, 1, 0, 0, 0, 0))
    archive = (0, 0, 0, 0, 1, 0, 1, 0)
    first = ((0, 0, 0, 0, 0, 0, 0, 7), *shift, (5, 5, 1, 1, 1, 1, 0, 0), archive)
    second = ((0, 0, 0, 0, 0, 0, 0, 11), *shift, (3, 3, 2, 2, 2, 1, 0, 0), archive)
    expected = (initial, (7, 1, 2, 3, 4, 37, 25),
                (11, 7, 1, 2, 3, 79, 29), (7, 11, 7, 1, 2, 175, 32))
    for ticks, answer in enumerate(expected):
        assert verify(initial, (first, second), ticks) == answer
    assert verify(initial, (second, first), 2) == (7, 11, 1, 2, 3, 112, 29)


def main():
    example()
    for seed in (0, -1, (1 << 1024) + 13):
        job = generate(seed, 0)
        validate(job, 0)
        assert verify(*job) == job[0]
        assert generate(seed, 1) == (*job[:2], 1)
        verify(*generate(seed, 1))
    rng = Random(290142)
    seen = set()
    for _ in range(240):
        seed = rng.randint(-(1 << 96), 1 << 96)
        ticks = rng.randrange(41)
        job = generate(seed, ticks)
        validate(job, ticks)
        assert generate(seed, ticks) == job
        state, schedule, _ = job
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        verify(*job)
        n = len(schedule)
        if n not in seen:
            seen.add(n)
            for t in (0, 1, n - 1, n, n + 1, 2 * n, 2 * n + 1):
                verify(state, schedule, t)
            partial = verify(state, schedule, n - 1)
            rotated = schedule[-1:] + schedule[:-1]
            assert verify(partial, rotated, n + 2) == verify(state, schedule, 2 * n + 1)
    assert seen == {4, 6, 8}
    print("Hand totals, order checks and 240 random schedules passed.")


if __name__ == "__main__":
    main()
