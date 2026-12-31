"""Compare daily manifest accounting with simultaneous affine updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for index in range(ticks):
        step = schedule[index % len(schedule)]
        state = tuple(row[-1] + sum(a * b for a, b in zip(row[:-1], state))
                      for row in step)
    return state


def hand_example():
    # The first leg carries 11 through parcels and 21 newly loaded parcels.
    # The second carries 10 through parcels and 26 newly loaded parcels.
    state = (8, 3, 0, 0, 0)
    a = ((0, 1, 0, 0, 0, 5), (0, 0, 0, 0, 0, 2), (0, 0, 1, 0, 0, 100),
         (100, 100, 0, 1, 0, 2100), (1, 0, 0, 0, 1, 14))
    b = ((0, 1, 0, 0, 0, 7), (0, 0, 0, 0, 0, 4), (0, 0, 1, 0, 0, 120),
         (120, 120, 0, 1, 0, 3120), (1, 0, 0, 0, 1, 15))
    c = ((0, 1, 0, 0, 0, 6), (0, 0, 0, 0, 0, 3), (0, 0, 1, 0, 0, 110),
         (110, 110, 0, 1, 0, 2970), (1, 0, 0, 0, 1, 18))
    week = (a, b, a, b, b, a, c)
    assert direct(state, week, 1) == (8, 2, 100, 3200, 22)
    assert direct(state, week, 2) == (9, 4, 220, 7520, 45)
    assert direct(state, (b, a) + week[2:], 2) == (9, 2, 220, 7940, 47)
    assert direct(state, week, 7) == (8, 3, 770, 27820, 168)
    assert direct(state, week, 8) == (8, 2, 870, 31020, 190)


def check(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, count = args
    assert type(count) is int and count == ticks
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 7
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    for leg in schedule:
        assert type(leg) is tuple and len(leg) == 5
        for row in leg:
            assert type(row) is tuple and len(row) == 6
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        km, one, two, three = leg[2][-1], leg[4][-1], leg[0][-1], leg[1][-1]
        assert 90 <= km <= 217 and 14 <= one <= 45 and 5 <= two <= 20 and 2 <= three <= 9
        assert leg[3][-1] == km * (one + two + three)
    got = direct(*args)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == generic(*args), (seed, ticks, got)
    assert generic(state, schedule, 7)[:2] == state[:2]
    assert generate(seed, ticks) == args


def main():
    hand_example()
    for ticks in range(16):
        check(-2**80, ticks)
    rng = Random(602)
    for _ in range(240):
        check(rng.randrange(-10**15, 10**15), rng.randrange(36))
    print("Verified 240 random trips, 16 boundary prefixes and both hand-calculated orders")


if __name__ == "__main__":
    main()
