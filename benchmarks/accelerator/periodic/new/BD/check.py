"""Compare individual rows with an independent simultaneous update."""

import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 80
    for t in range(ticks):
        old = state
        state = tuple(row[-1] + sum(row[i] * old[i] for i in range(len(old)))
                      for row in schedule[t % len(schedule)])
    return state


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, horizon = job
    assert type(horizon) is int and horizon == ticks and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 6
    assert all(type(x) is int and 0 < x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) in (6, 8, 10)
    foundation = state[3] // state[0]
    assert foundation in (2, 4, 6, 8, 10)
    assert state[3:] == tuple(foundation * x for x in state[:3])
    moves = []
    for t, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        for i in range(3):
            assert step[i][:-1] == tuple(int(j == 2 - i) for j in range(6))
            source = 2 - i if t % 2 else i
            assert step[3 + i][:-1] == tuple(int(j in (source, 3 + i)) for j in range(6))
        changes = tuple(row[-1] for row in step[3:])
        assert tuple(row[-1] for row in step[:3]) == changes[::-1]
        if t % 2:
            assert changes == (0, 0, 0)
        else:
            a, b, c = changes
            assert a == 1 + max(0, -b) and c == 1 - max(0, b)
            if b:
                moves.append(b)
    assert len(moves) == 2 and moves[0] == -moves[1]
    ridges = len(schedule) // 2
    jump = moves[0]
    assert 1 <= jump < ridges
    assert state[2] > jump
    widths = simulate(state, schedule, len(schedule))[:3]
    assert widths == (state[0] + ridges + jump, state[1], state[2] + ridges - jump)

    # The linear rows permute widths and add one width to each running
    # total. Even an absolute offset of five at every step stays small.
    assert max(state[:3]) <= 32 and max(state[3:]) <= 320
    bound = 320 + 32 * ticks + 5 * ticks * (ticks + 1) // 2
    assert bound.bit_length() < 128
    return jump


def compare(state, schedule, ticks):
    expected = simulate(state, schedule, ticks)
    answer = direct(state, schedule, ticks)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected and min(answer[:3]) > 0
    # Two new stitches on each outward row. Each pair of rows uses its
    # new width twice, and an unfinished pair uses the next width once.
    pairs, odd = divmod(ticks, 2)
    width = sum(state[:3])
    assert sum(answer[:3]) == width + 2 * (pairs + odd)
    assert sum(answer[3:]) - sum(state[3:]) == ticks * width + 2 * (pairs + odd) * (pairs + 1)


def hand_check():
    state = (8, 3, 12, 16, 6, 24)
    widen = (
        (0, 0, 1, 0, 0, 0, -1), (0, 1, 0, 0, 0, 0, 2), (1, 0, 0, 0, 0, 0, 1),
        (1, 0, 0, 1, 0, 0, 1), (0, 1, 0, 0, 1, 0, 2), (0, 0, 1, 0, 0, 1, -1),
    )
    back = (
        (0, 0, 1, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0, 0), (1, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 1, 0, 0, 0), (0, 1, 0, 0, 1, 0, 0), (1, 0, 0, 0, 0, 1, 0),
    )
    grow = (
        (0, 0, 1, 0, 0, 0, 1), (0, 1, 0, 0, 0, 0, 0), (1, 0, 0, 0, 0, 0, 1),
        (1, 0, 0, 1, 0, 0, 1), (0, 1, 0, 0, 1, 0, 0), (0, 0, 1, 0, 0, 1, 1),
    )
    narrow = (
        (0, 0, 1, 0, 0, 0, 1), (0, 1, 0, 0, 0, 0, -2), (1, 0, 0, 0, 0, 0, 3),
        (1, 0, 0, 1, 0, 0, 3), (0, 1, 0, 0, 1, 0, -2), (0, 0, 1, 0, 0, 1, 1),
    )
    pattern = (widen, back, grow, back, narrow, back)
    expected = (
        state, (11, 5, 9, 25, 11, 35), (9, 5, 11, 34, 16, 46),
        (12, 5, 10, 44, 21, 58), (10, 5, 12, 54, 26, 70),
        (13, 3, 13, 67, 29, 83), (13, 3, 13, 80, 32, 96),
        (12, 5, 14, 94, 37, 108),
    )
    for ticks, values in enumerate(expected):
        assert simulate(state, pattern, ticks) == direct(state, pattern, ticks) == values


if __name__ == "__main__":
    hand_check()
    rng = Random(802041)
    variants = set()
    for _ in range(384):
        seed = rng.randint(-10**20, 10**20)
        ticks = rng.randrange(81)
        job = generate(seed, ticks)
        assert job == generate(seed, ticks)
        jump = validate(job, ticks)
        compare(*job)
        full = generate(seed, 10**15)
        assert full[:2] == job[:2]
        validate(full, 10**15)
        variants.add((len(job[1]), jump))
    assert variants == {(2 * m, k) for m in (3, 4, 5) for k in range(1, m)}
    print("Hand pattern, 384 direct comparisons and horizon checks passed")
