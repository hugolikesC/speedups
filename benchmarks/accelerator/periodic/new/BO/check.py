"""Independent simulation, physical stock accounting and growth checks."""

from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    assert 0 <= ticks <= 64
    for step in islice(cycle(schedule), ticks):
        state = tuple(row[-1] + sum(a*x for a, x in zip(row[:-1], state))
                      for row in step)
    return state


def vector(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(x) is int for x in values)


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, count = job
    assert type(count) is int and count == ticks
    vector(state, 6)
    assert min(state) >= 0 and max(state) <= 1_000_000
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == 6
        for row in step:
            vector(row, 7)
            assert max(map(abs, row)) <= 1_000_000


def hand_check():
    # The four simultaneous pickup triples are (18, 3, 3), (22, 4, 2),
    # (20, 5, 1) and (14, 2, 2). Each refill has 24 copies.
    expected = (
        (37, 22, 23, 96, 0, 0),
        (44, 19, 19, 72, 24, 20),
        (41, 22, 15, 48, 52, 37),
        (38, 21, 17, 24, 78, 51),
        (39, 24, 19, 96, 96, 66),
        (40, 21, 21, 72, 120, 82),
    )
    for t, wanted in enumerate(expected):
        job = generate(0, t)
        assert simulate(*job) == direct(*job) == wanted
    state, schedule, _ = generate(0, 0)
    assert simulate(state, schedule[::-1], 4) != expected[4]


def inventory(state, schedule):
    # Keep carts in physical identity order and follow each through the rooms.
    carts = list(state[:3])
    storage, issued, inspected = state[3:]
    received = 0
    sleeve = -schedule[0][3][-1]
    assert 24 <= sleeve <= 39
    pose = state
    for t in range(12):
        step = schedule[t % 4]
        pickup = (-step[1][-1], -step[2][-1], -step[5][-1])
        assert min(pickup) > 0
        for room, copies in enumerate(pickup):
            cart = (room - t) % 3
            assert carts[cart] >= copies
            carts[cart] -= copies
            issued += copies
        returning = (2 - t) % 3
        inspected += carts[returning]
        assert storage >= sleeve
        storage -= sleeve
        carts[returning] += sleeve
        if t % 4 == 3:
            storage += 4 * sleeve
            received += 4 * sleeve
        assert sum(carts) + storage + issued == sum(state[:4]) + received
        stations = tuple(carts[(i - t - 1) % 3] for i in range(3))
        pose = simulate(pose, (step,), 1)
        assert pose == stations + (storage, issued, inspected)
    assert pose[:4] == state[:4] and issued == 12 * sleeve
    assert inspected > 0


def growth(state, schedule):
    # On every phase, a twelve-slot block fixes stock and adds only to
    # counters. Therefore the difference from the identity squares to zero.
    largest = max(sum(map(abs, row)) for step in schedule for row in step)
    for phase in range(4):
        rotated = schedule[phase:] + schedule[:phase]
        base = simulate((0,) * 6, rotated, 12)
        assert base[:4] == (0, 0, 0, 0)
        for i in range(6):
            unit = tuple(int(i == j) for j in range(6))
            result = simulate(unit, rotated, 12)
            column = tuple(a - b for a, b in zip(result, base))
            assert column == unit[:5] + (unit[5] + (4 if i < 3 else 0),)
        # An affine row sum bound covers any number of complete blocks,
        # then at most eleven remaining steps, including arbitrary offsets.
        block_norm = 1 + (10**15 // 12) * max(abs(base[4]), abs(base[5]) + 12)
        assert (max(state) * block_norm * largest**11).bit_length() <= 4096


def main():
    hand_check()
    for seed in (0, -1, 4080, 2**26 - 1, 2**290 + 101, -2**275 - 55):
        state, schedule, _ = generate(seed, 0)
        inventory(state, schedule)
        growth(state, schedule)
        for t in range(25):
            assert direct(state, schedule, t) == simulate(state, schedule, t)
    rng = Random(5506)
    for _ in range(256):
        seed = rng.randrange(-2**96, 2**96)
        ticks = rng.randrange(65)
        job = generate(seed, ticks)
        validate(job, ticks)
        assert generate(seed, ticks) == job
        assert generate(seed, 10**15) == job[:2] + (10**15,)
        inventory(*job[:2])
        result = direct(*job)
        vector(result, 6)
        assert result == simulate(*job), (seed, ticks)
        assert job == generate(seed, ticks)
    print("Checks passed.")


if __name__ == "__main__":
    main()
