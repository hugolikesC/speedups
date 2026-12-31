"""Compare the cursor replay with independent simultaneous row updates."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 80
    phase = 0
    for _ in range(ticks):
        following = []
        for row in schedule[phase]:
            value = row[-1]
            for j, x in enumerate(state):
                value += row[j] * x
            following.append(value)
        state = tuple(following)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def check_job(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) in (3, 6, 9)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert 4 <= step[2][-1] <= 11
        assert step[1][0] in (-1, 1)
    for i in range(0, len(schedule), 3):
        rise, crest, fall = schedule[i:i + 3]
        assert 1 <= rise[3][-1] <= 4
        assert crest[3][-1] == 0 and fall[3][-1] == -rise[3][-1]
        assert rise[1][0] == crest[1][0] == fall[1][0]


def compare(state, schedule, ticks):
    expected = simulate(state, schedule, ticks)
    actual = direct(state, schedule, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    x, y, gx, gy, number = actual
    assert number == state[4] + ticks
    assert (x - gx)**2 + (y - gy)**2 == (state[0] - state[2])**2 + (state[1] - state[3])**2
    rounds, tail = divmod(ticks, len(schedule))
    for index in (2, 3):
        stride = sum(step[index][-1] for step in schedule)
        residual = sum(step[index][-1] for step in schedule[:tail])
        assert actual[index] == state[index] + rounds * stride + residual


def hand_example():
    # From displacement (2, 1) the next four displacements are (-1, 2),
    # (-2, -1), (1, -2) and (2, 1). The guide advances separately.
    schedule = tuple((
        (0, -1, 1, 1, 0, dx),
        (1, 0, -1, 1, 0, dy),
        (0, 0, 1, 0, 0, dx),
        (0, 0, 0, 1, 0, dy),
        (0, 0, 0, 0, 1, 1),
    ) for dx, dy in ((5, 2), (6, 0), (4, -2)))
    expected = (
        (12, 5, 10, 4, 37),
        (14, 8, 15, 6, 38),
        (19, 5, 21, 6, 39),
        (26, 2, 25, 4, 40),
        (32, 7, 30, 6, 41),
    )
    for ticks, answer in enumerate(expected):
        assert simulate(expected[0], schedule, ticks) == answer
        assert direct(expected[0], schedule, ticks) == answer


def main():
    hand_example()
    rng = Random(175813)
    lengths = set()
    turns = set()
    for trial in range(256):
        seed = rng.randint(-(1 << 65), 1 << 65)
        ticks = rng.randint(0, 80)
        job = generate(seed, ticks)
        check_job(job)
        state, schedule, horizon = job
        assert horizon == ticks and generate(seed, ticks) == job
        assert generate(seed, 0) == (state, schedule, 0)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        p = len(schedule)
        lengths.add(p)
        turns.update(step[1][0] for step in schedule)
        compare(*job)
        if trial < 16:
            for stop in (0, 1, p - 1, p, p + 1, 2 * p + 1):
                compare(state, schedule, stop)
            # A zero vector and the five coordinate vectors determine each
            # affine move. Check them separately, including the absolute count.
            basis = [(0,) * 5] + [tuple(int(i == j) for i in range(5)) for j in range(5)]
            for step in schedule:
                for vector in basis:
                    compare(vector, (step,), 1)
    assert lengths == {3, 6, 9} and turns == {-1, 1}
    print("Verified 256 random runs, phase boundaries, basis vectors and hand answers.")


if __name__ == "__main__":
    main()
