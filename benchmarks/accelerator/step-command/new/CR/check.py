"""Check conveyor updates using the rows and independent hand totals."""

from itertools import cycle
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inputs(seed, ticks):
    case = generate(seed, ticks)
    assert type(case) is tuple and len(case) == 3
    assert case == generate(seed, ticks)
    state, schedule, count = case
    assert type(count) is int and count == ticks
    assert (state, schedule) == generate(seed, 10**15)[:2]
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        assert 0 < step[0][-1] <= 5019 and 2 <= step[4][0] <= 7
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    return case


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 100
    for _, step in zip(range(ticks), cycle(schedule)):
        state = tuple(row[-1] + sum(a*x for a, x in zip(row, state)) for row in step)
    return state


def check_hand():
    # Two seconds with 5000 g, then four with 3350 g, then six with 3550 g.
    expected = (
        (900, 1600, 2500, 0, 0),
        (850, 900, 1600, 2500, 10000),
        (1800, 850, 900, 4100, 23400),
        (4000, 1800, 850, 5000, 44700),
        (1200, 4000, 1800, 5850, 64650),
        (850, 1200, 4000, 7650, 78650),
    )
    for ticks, answer in enumerate(expected):
        case = inputs(0, ticks)
        assert direct(*case) == generic(*case) == answer


def check_short():
    rng = Random(603)
    for _ in range(256):
        seed = rng.randint(-10**12, 10**12)
        state, schedule, ticks = inputs(seed, rng.randint(0, 83))
        got = direct(state, schedule, ticks)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == generic(state, schedule, ticks), (seed, ticks)
        supplied = sum(step[0][-1] for _, step in zip(range(ticks), cycle(schedule)))
        assert sum(got[:3]) + got[3] == sum(state[:3]) + supplied


def compose(left, right):
    columns = tuple(zip(*right))
    result = tuple(tuple(sum(x*y for x, y in zip(row, col)) for col in columns)
                   for row in left)
    assert all(v.bit_length() <= 67 for row in result for v in row)
    return result


def check_horizon(seed):
    state, schedule, ticks = inputs(seed, 10**15)
    identity = tuple(tuple(int(i == j) for j in range(6)) for i in range(6))
    period = identity
    for step in schedule:
        period = compose(step + (identity[-1],), period)
    repetitions = ticks // len(schedule)
    power = identity
    remaining = repetitions
    while remaining:
        if remaining & 1:
            power = compose(period, power)
        remaining >>= 1
        if remaining:
            period = compose(period, period)

    # After the first four deliveries all three positions repeat every period.
    first = generic(state, schedule, 4)
    second = generic(state, schedule, 8)
    assert first[:3] == second[:3]
    expected = tuple(x + (repetitions - 1) * (y - x) for x, y in zip(first, second))
    got = tuple(sum(a*b for a, b in zip(row, state + (1,))) for row in power)
    assert got == expected + (1,)
    assert max(v.bit_length() for v in got) <= 67


if __name__ == "__main__":
    check_hand()
    check_short()
    for sample in (0, 1, -1, 10**30 + 7):
        check_horizon(sample)
    print("Passed hand totals, 256 random runs and four long composition checks.")
