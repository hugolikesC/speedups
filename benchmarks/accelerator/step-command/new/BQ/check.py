"""Check camera keyframes independently by simultaneous affine rows."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    assert 0 <= ticks <= 100
    index = 0
    for _ in range(ticks):
        state = tuple(row[-1] + sum(a * b for a, b in zip(row[:-1], state))
                      for row in schedule[index])
        index += 1
        if index == len(schedule):
            index = 0
    return state


def vector(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(v) is int and abs(v) <= 1000000 for v in values)


def hand_example():
    start = (10, 20, 410, 220)
    schedule = (
        ((1, 0, 0, 0, 3), (0, 1, 0, 0, 1), (1, 1, 0, -1, 4), (-1, 1, 1, 0, 0)),
        ((1, 0, 0, 0, 1), (0, 1, 0, 0, -2), (1, 1, 0, -1, 0), (-1, 1, 1, 0, 0)),
        ((1, 0, 0, 0, 2), (0, 1, 0, 0, 3), (1, 1, 0, -1, 2), (-1, 1, 1, 0, 4)),
    )
    # The first offset (400, 200) turns to (-200, 400), then shifts
    # by (1, -1) before adding the new subject position (13, 21).
    expected = (start, (13, 21, -186, 420), (14, 19, -386, -178),
                (16, 22, 213, -377), (19, 23, 419, 219))
    for ticks, answer in enumerate(expected):
        assert direct(start, schedule, ticks) == answer == evaluate(start, schedule, ticks)


def check():
    hand_example()
    rng = Random(4185)
    periods = set()
    for _ in range(256):
        seed, ticks = rng.randint(-10**9, 10**9), rng.randint(0, 100)
        args = generate(seed, ticks)
        assert type(args) is tuple and args == generate(seed, ticks)
        state, schedule, count = args
        assert type(count) is int and count == ticks
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        vector(state, 4)
        assert type(schedule) is tuple and len(schedule) in (3, 5, 7, 9)
        periods.add(len(schedule))
        for step in schedule:
            assert type(step) is tuple and len(step) == 4
            for row in step:
                vector(row, 5)
        answer = direct(*args)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == evaluate(*args), (seed, ticks)

        # Four sheets restore the relative camera offset exactly.
        dx = 4 * sum(step[0][-1] for step in schedule)
        dy = 4 * sum(step[1][-1] for step in schedule)
        x, y, u, v = state
        assert evaluate(state, schedule, 4 * len(schedule)) == (x+dx, y+dy, u+dx, v+dy)
    assert periods == {3, 5, 7, 9}
    print("Passed 256 random cases, period identities and the hand example")


if __name__ == "__main__":
    check()
