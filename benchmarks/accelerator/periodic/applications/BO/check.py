"""Check the affine rows, physical stops and hand-written arm controller."""

from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    for step in islice(cycle(schedule), ticks):
        state = tuple(row[-1] + sum(a * b for a, b in zip(row[:-1], state))
                      for row in step)
    return state


def vector(v, n):
    assert type(v) is tuple and len(v) == n
    assert all(type(x) is int for x in v)


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, count = job
    assert type(count) is int and count == ticks
    vector(state, 6)
    assert max(map(abs, state)) <= 1_000_000
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == 6
        for row in step:
            vector(row, 7)
            assert max(map(abs, row)) <= 1_000_000


def hand_example():
    # Shoulder at (300, -200), links 200 and 100, initially pointing right.
    expected = (
        (500, -200, 600, -200, 0, 0),
        (300, 0, 300, 100, 300, 100),
        (300, 0, 400, 0, 700, 100),
        (100, -200, 100, -100, 800, 0),
        (100, -200, 0, -200, 800, -200),
        (300, -400, 300, -500, 1100, -700),
        (300, -400, 200, -400, 1300, -1100),
        (500, -200, 500, -300, 1800, -1400),
        (500, -200, 600, -200, 2400, -1600),
    )
    for ticks, result in enumerate(expected):
        job = generate(0, ticks)
        assert direct(*job) == evaluate(*job) == result
    # Swapping the first two commands preserves the final pose but changes
    # the first sample. Checking only the endpoint would miss this error.
    state, steps, _ = generate(0, 2)
    swapped = evaluate(state, (steps[1], steps[0]), 2)
    assert swapped[:4] == expected[2][:4] and swapped[4:] != expected[2][4:]


def orientations(x, y):
    return (x, y), (-y, x), (-x, -y), (y, -x)


def verify_geometry(state, schedule):
    ex, ey, x, y, sx, sy = state
    assert sx == sy == 0
    s, d = schedule[0][0][-1], schedule[0][1][-1]
    ax, ay = (s - d) // 2, (s + d) // 2
    assert (ax + ay, ay - ax) == (s, d)
    upper = orientations(ex - ax, ey - ay)
    fore = orientations(x - ex, y - ey)
    ux, uy = upper[0]
    vx, vy = fore[0]
    assert ux * vy == uy * vx and ux * vx + uy * vy > 0
    assert ux * uy == 0 and 200 <= abs(ux) + abs(uy) <= 327
    assert 100 <= abs(vx) + abs(vy) <= 227

    # Absolute quarter-turn indices for each link, relative to its start.
    headings = ((1, 1), (1, 0), (2, 1), (2, 2),
                (3, 3), (3, 2), (0, 3), (0, 0))
    actual = state
    contacts = set()
    for step, (a, b) in zip(cycle(schedule), headings):
        ex, ey = ax + upper[a][0], ay + upper[a][1]
        x, y = ex + fore[b][0], ey + fore[b][1]
        assert max(abs(x), abs(y)) <= 1363
        sx += x
        sy += y
        contacts.add((x, y))
        actual = evaluate(actual, (step,), 1)
        assert actual == (ex, ey, x, y, sx, sy)
    assert len(contacts) == 8
    assert actual == state[:4] + (8 * ax, 8 * ay)


def verify_translation(schedule):
    # The zero vector and six basis vectors determine an affine map.
    # Check all four starting phases of the eight-tick translation.
    s, d = schedule[0][0][-1], schedule[0][1][-1]
    shift = (0, 0, 0, 0, 4 * (s - d), 4 * (s + d))
    for phase in range(4):
        rotated = schedule[phase:] + schedule[:phase]
        for k in range(-1, 6):
            start = tuple(int(i == k) for i in range(6))
            expected = tuple(x + delta for x, delta in zip(start, shift))
            assert evaluate(start, rotated, 8) == expected


def main():
    hand_example()
    rng = Random(487251)
    for seed in (0, -1, -4, 1, 2, 3, 2**300 + 43, -2**300 - 11):
        state, schedule, _ = generate(seed, 0)
        verify_geometry(state, schedule)
        verify_translation(schedule)
        for ticks in range(13):
            job = generate(seed, ticks)
            assert direct(*job) == evaluate(*job)
    for _ in range(256):
        seed = rng.randrange(-2**72, 2**72)
        ticks = rng.randrange(65)
        job = generate(seed, ticks)
        validate(job, ticks)
        assert job == generate(seed, ticks)
        assert generate(seed, 10**15) == job[:2] + (10**15,)
        verify_geometry(*job[:2])
        expected = evaluate(*job)
        result = direct(*job)
        vector(result, 6)
        assert result == expected, (seed, ticks, result, expected)
        assert job == generate(seed, ticks)
    print("Passed 256 random runs, signed seed cases, eight-stop geometry and hand checks.")


if __name__ == "__main__":
    main()
