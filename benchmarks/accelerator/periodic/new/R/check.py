"""Independent verification of the channel schedule and integer results."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for t in range(ticks):
        rows = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(c * old for c, old in zip(row[:-1], state))
                      for row in rows)
    return state


def compare(state, schedule, ticks, hand=None):
    reference = generic(state, schedule, ticks)
    if hand is not None:
        assert reference == hand, (reference, hand)
    result = direct(state, schedule, ticks)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == reference, (state, schedule, ticks, result, reference)


def example():
    first = ((0, 1, 0, 0, 0, 0, 2),
             (0, 0, 1, 0, 0, 0, -3),
             (1, 0, 0, 0, 0, 0, -2),
             (0, 2, 0, 1, 0, 0, 4),
             (0, 0, 2, 0, 1, 0, -6),
             (2, 0, 0, 0, 0, 1, -4))
    second = ((0, 1, 0, 0, 0, 0, -1),
              (0, 0, 1, 0, 0, 0, 3),
              (1, 0, 0, 0, 0, 0, 1),
              (0, 3, 0, 1, 0, 0, -3),
              (0, 0, 3, 0, 1, 0, 9),
              (3, 0, 0, 0, 0, 1, 3))
    start = (10, 20, 30, 100, 200, 300)
    compare(start, (first, second), 0, start)
    compare(start, (first, second), 1, (22, 27, 8, 144, 254, 316))
    compare(start, (first, second), 2, (26, 11, 23, 222, 287, 385))
    compare(start, (first, second), 3, (13, 20, 24, 248, 327, 433))
    compare(start, (second, first), 2, (35, 8, 17, 227, 315, 367))
    compare((0, 4095, 0, 0, 100, 0), (first, second), 1,
            (4097, -3, -2, 8194, 94, -4))


def validate(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and len(job) == 3 and job == generate(seed, ticks)
    state, schedule, count = job
    assert type(count) is int and count == ticks
    assert type(state) is tuple and len(state) == 6
    assert all(type(x) is int and 0 <= x < 4096 for x in state)
    assert type(schedule) is tuple and 3 <= len(schedule) <= 7
    assert generate(seed, 0) == (state, schedule, 0)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        weight = sum(step[3][:3])
        assert 1 <= weight <= 4
        for i in range(3):
            src = (i + 1) % 3
            assert abs(step[i][-1]) <= 11
            assert step[i][:-1] == tuple(int(j == src) for j in range(6))
            assert step[i + 3][-1] == weight * step[i][-1]
            assert step[i + 3][:-1] == tuple(weight * int(j == src) + int(j == i + 3)
                                              for j in range(6))
    compare(*job)


def main():
    example()
    for seed in (0, 1, -1, -(1 << 100), 10**40 + 7):
        period = len(generate(seed, 0)[1])
        for ticks in range(2 * period + 1):
            validate(seed, ticks)
    rng = Random(940217)
    for _ in range(256):
        validate(rng.randint(-10**12, 10**12), rng.randint(0, 93))

    # The same bound applies to any unit input, and hence to all coefficients.
    horizon = 10**15
    layer_bound = 4095 + 11 * horizon
    assert (4095 + 4 * horizon * layer_bound).bit_length() <= 106
    print("Passed hand calculations, schedule boundaries and 256 random cases.")


if __name__ == "__main__":
    main()
