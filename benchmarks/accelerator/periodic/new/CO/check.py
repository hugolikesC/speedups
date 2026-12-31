"""Validate silent playback using simultaneous affine updates on small inputs."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 128
    while ticks:
        for step in schedule:
            state = tuple(row[-1] + sum(c * v for c, v in zip(row[:-1], state))
                          for row in step)
            ticks -= 1
            if not ticks:
                break
    return state


def validate(state, schedule):
    assert type(state) is tuple and len(state) == 6
    assert all(type(v) is int and abs(v) <= 1000000 for v in state)
    assert type(schedule) is tuple and len(schedule) in (6, 8)
    assert all(state[i] > state[i + 1] for i in (0, 2, 4))
    selected = set()
    bound = 0
    for step in schedule:
        assert type(step) is tuple and len(step) == 6
        for row in step:
            assert type(row) is tuple and len(row) == 7
            assert all(type(c) is int and abs(c) <= 1000000 for c in row)
            assert sum(abs(c) for c in row[:-1]) <= 1
            bound = max(bound, abs(row[-1]))
        shift = step[1][-1]
        assert shift < 0
        for i in (0, 2, 4):
            latest, older = step[i:i + 2]
            assert older[-1] == shift
            if latest[i] == 1:
                assert latest[-1] == shift and older[i + 1] == 1
            else:
                assert latest[:-1] == (0,) * 6 and older[i] == 1
                selected.add(i)
    assert selected == {0, 2, 4}
    # Compositions still copy at most one old coordinate per output.
    assert (1000000 + bound * 10**15).bit_length() <= 70


def by_hand():
    start = (110, 70, 95, 40, 100, 65)
    first = (
        (0, 0, 0, 0, 0, 0, 128), (1, 0, 0, 0, 0, 0, -20),
        (0, 0, 1, 0, 0, 0, -20), (0, 0, 0, 1, 0, 0, -20),
        (0, 0, 0, 0, 0, 0, 124), (0, 0, 0, 0, 1, 0, -20),
    )
    second = (
        (1, 0, 0, 0, 0, 0, -12), (0, 1, 0, 0, 0, 0, -12),
        (0, 0, 0, 0, 0, 0, 132), (0, 0, 1, 0, 0, 0, -12),
        (0, 0, 0, 0, 1, 0, -12), (0, 0, 0, 0, 0, 1, -12),
    )
    # The first lane's older coordinate takes 110 - 20 on the first tick.
    answers = (start, (128, 90, 75, 20, 124, 80),
               (116, 78, 132, 63, 112, 68), (128, 96, 112, 43, 124, 92))
    for ticks, expected in enumerate(answers):
        assert direct(start, (first, second), ticks) == expected
        assert simulate(start, (first, second), ticks) == expected
    reverse = (128, 78, 112, 63, 124, 68)
    assert direct(start, (second, first), 2) == reverse
    assert simulate(start, (second, first), 2) == reverse


def main():
    by_hand()
    rng = Random(2081)
    periods = set()
    for _ in range(240):
        seed = rng.randint(-(1 << 80), 1 << 80)
        ticks = rng.randint(0, 96)
        job = generate(seed, ticks)
        assert type(job) is tuple and len(job) == 3
        state, schedule, steps = job
        assert type(steps) is int and steps == ticks
        validate(state, schedule)
        period = len(schedule)
        periods.add(period)
        for count in (0, period - 1, period, period + 1, ticks):
            answer = direct(state, schedule, count)
            assert type(answer) is tuple and all(type(x) is int for x in answer)
            assert answer == simulate(state, schedule, count), (seed, count)
            assert all(answer[i] > answer[i + 1] for i in (0, 2, 4))
        # Each lane receives at least two new markers over two periods.
        settled = simulate(state, schedule, 2 * period)
        assert simulate(settled, schedule, period) == settled
        assert simulate(tuple(-x for x in state), schedule, 2 * period) == settled
        assert generate(seed, ticks) == job
        assert generate(seed, 10**15) == (state, schedule, 10**15)
    assert periods == {6, 8}
    for seed in (0, -1, 1, -(1 << 512) + 13):
        state, schedule, length = generate(seed, 0)
        validate(state, schedule)
        assert length == 0 and direct(state, schedule, 0) == state
        assert generate(seed, 10**15 - 1) == (state, schedule, 10**15 - 1)
    print("Hand calculations, 240 random jobs, boundaries and growth bounds passed.")


if __name__ == "__main__":
    main()
