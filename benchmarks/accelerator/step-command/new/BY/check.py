"""Compare the display loop with simultaneous row updates and rotation counts."""

from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _schedule, direct, generate


def check_schema(state, schedule, ticks):
    assert type(state) is tuple and len(state) == 6
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 2
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(ticks) is int and 0 <= ticks <= 10**15


def apply_step(state, step):
    return tuple(row[-1] + sum(c * v for c, v in zip(row[:-1], state))
                 for row in step)


def literal_rows(state, schedule, ticks):
    for step in islice(cycle(schedule), ticks):
        state = apply_step(state, step)
    return state


def hand_example():
    state = (14, 21, 10, 100, 200, 80)
    schedule = _schedule(5, 2)
    # Five weekdays give 70 and 105 book-days. Twenty-four books move.
    for ticks, expected in (
        (0, state),
        (1, (10, 21, 14, 170, 305, 104)),
        (2, (10, 14, 21, 190, 347, 139)),
        (3, (21, 14, 10, 240, 417, 170)),
        (6, (14, 21, 10, 415, 515, 260)),
    ):
        assert direct(state, schedule, ticks) == literal_rows(state, schedule, ticks) == expected
    assert literal_rows(state, schedule[::-1], 2)[:3] == (21, 10, 14)


def compose(after, before):
    last = (0,) * len(before) + (1,)
    columns = tuple(zip(*(before + (last,))))
    result = tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                   for row in after)
    assert max(abs(x) for row in result for x in row).bit_length() < 64
    return result


def check_horizon(weekdays, weekend):
    schedule = _schedule(weekdays, weekend)
    initial = (17, 26, 11, 3500, 6701, 3111)
    stock = sum(initial[:3])
    # Each set spends one whole week's worth of open days on each display
    # over six ticks. Each book changes locations four times.
    horizon = 10**15
    rounds, extra = divmod(horizon, 6)
    days = rounds * stock * (weekdays + weekend)
    closed = initial[:3] + (initial[3] + days, initial[4] + days,
                            initial[5] + 4 * rounds * stock)
    expected = literal_rows(closed, schedule, extra)

    state = initial
    power = compose(schedule[1], schedule[0])
    weeks = horizon // 2
    while weeks:
        if weeks & 1:
            state = apply_step(state, power)
        weeks //= 2
        if weeks:
            power = compose(power, power)
    assert state == expected


def main():
    hand_example()
    rng = Random(600017)
    for _ in range(256):
        seed = rng.getrandbits(48) - 2**47
        ticks = rng.randrange(45)
        data = generate(seed, ticks)
        assert type(data) is tuple and len(data) == 3
        state, schedule, duration = data
        assert duration == ticks
        check_schema(*data)
        assert generate(seed, ticks) == data
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        result = direct(*data)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == literal_rows(*data)
        assert sorted(result[:3]) == sorted(state[:3])
        assert literal_rows(state, schedule, 2)[:3] == (state[2], state[0], state[1])
    for weekdays in (4, 5):
        for weekend in (1, 2):
            check_horizon(weekdays, weekend)
    print("Checked hand results, 256 random runs and four long schedule identities")


if __name__ == "__main__":
    main()
