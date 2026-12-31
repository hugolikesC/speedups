"""Verify the encoded updates and independently track three display buffers."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        state = tuple(row[-1] + sum(c * x for c, x in zip(row, state)) for row in step)
    return state


def buffers(state, schedule, ticks):
    # Each buffer stores the left endpoints of two half-open pixel intervals.
    slots = [list(state[4:6]), list(state[2:4]), list(state[:2])]
    heights = (schedule[0][6][0], schedule[0][6][5])
    total = state[-1]
    for i in range(ticks):
        slot = i % 3
        step = schedule[i % len(schedule)]
        for band in range(2):
            old = slots[slot][band]
            new = slots[slot - 1][band] + step[band][-1]
            overlap = min(old + 1024, new + 1024) - max(old, new)
            assert 0 < overlap < 1024
            total += heights[band] * (1024 - overlap)
            slots[slot][band] = new
    positions = [x for age in (1, 2, 3) for x in slots[(ticks - age) % 3]]
    return tuple(positions + [total])


def manual():
    # On the first refresh each band exposes five columns, drawing 5 * 96
    # pixels. The third refresh exposes five top and four bottom columns.
    state, schedule, _ = generate(42, 0)
    assert (schedule[0][6][0], schedule[0][6][5]) == (60, 36)
    targets = (
        (0, (9024, -8314, 9023, -8313, 9021, -8311, 294912)),
        (1, (9026, -8316, 9024, -8314, 9023, -8313, 295392)),
        (2, (9027, -8317, 9026, -8316, 9024, -8314, 295776)),
        (3, (9029, -8318, 9027, -8317, 9026, -8316, 296220)),
        (4, (9030, -8320, 9029, -8318, 9027, -8317, 296604)),
        (10, (9039, -8328, 9038, -8327, 9036, -8325, 299124)),
        (11, (9041, -8330, 9039, -8328, 9038, -8327, 299604)),
    )
    for n, expected in targets:
        assert direct(state, schedule, n) == expected
        assert generic(state, schedule, n) == expected
        assert buffers(state, schedule, n) == expected


def validate(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, horizon = args
    assert type(horizon) is int and horizon == ticks
    assert type(state) is tuple and len(state) == 7
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 10
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

    assert generate(seed, ticks) == args
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    us = tuple(step[0][-1] for step in schedule)
    vs = tuple(step[1][-1] for step in schedule)
    assert 1 <= min(us) < max(us) <= 3
    assert -3 <= min(vs) < max(vs) <= -1
    assert us == us[:2] * 5 and vs == vs[:5] * 2
    assert tuple(state[k] - state[k + 2] for k in (0, 2)) == (us[-1], us[-2])
    assert tuple(state[k] - state[k + 2] for k in (1, 3)) == (vs[-1], vs[-2])
    ht, hb = schedule[0][6][0], schedule[0][6][5]
    assert ht > 0 and hb > 0 and ht + hb == 96
    assert state[-1] == 3 * 1024 * 96

    # Three successive shifts expose at most nine columns in either band.
    assert max(map(abs, state[:6])) + 3 * 10**15 < 2**52
    assert state[-1] + 9 * 96 * 10**15 < 2**60
    one = generic(state, schedule, 10)
    assert tuple(b - a for a, b in zip(state[:6], one[:6])) == (sum(us), sum(vs)) * 3
    assert one[-1] - state[-1] == 3 * (ht * sum(us) - hb * sum(vs))

    seen = direct(*args)
    assert type(seen) is tuple and all(type(x) is int for x in seen)
    assert seen == generic(*args) == buffers(*args), (seed, ticks)


if __name__ == "__main__":
    manual()
    rng = Random(27263)
    for _ in range(256):
        validate(rng.randrange(-10**24, 10**24), rng.randrange(128))
    for seed in (0, -1, 2**220 + 17, -10**99):
        for ticks in range(21):
            validate(seed, ticks)
    print("All checks passed.")
