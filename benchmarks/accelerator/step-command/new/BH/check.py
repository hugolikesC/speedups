"""Validate the preview schedule and all displayed totals."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def literal(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        state = tuple(row[-1] + sum(x * y for x, y in zip(state, row))
                      for row in schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def schema(data, ticks):
    assert type(data) is tuple and len(data) == 3
    state, schedule, length = data
    assert type(length) is int and length == ticks
    assert type(state) is tuple and len(state) == 3
    assert all(type(v) is int and 0 < v <= 1000000 for v in state)
    assert type(schedule) is tuple and len(schedule) == 3
    heading, detail = schedule[0][2][:2]
    assert 28 <= heading <= 40 and 52 <= detail <= 68
    assert state[2] == heading * state[0] + detail * state[1]
    limits = ((5, 10, 1, 2), (3, 6, 3, 5), (1, 2, 8, 15))
    for step, (low, high, smallest, largest) in zip(schedule, limits):
        assert type(step) is tuple and len(step) == 3
        for row in step:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
        orders, items = step[0][3], step[1][3]
        assert low <= orders <= high
        assert smallest * orders <= items <= largest * orders
        assert step[0][:3] == (1, 0, 0) and step[1][:3] == (0, 1, 0)
        assert step[2] == (heading, detail, 1, orders * heading + items * detail)


def check_small():
    rng = Random(783274)
    for trial in range(320):
        seed = rng.randint(-10**9, 10**9)
        ticks = trial if trial < 12 else rng.randint(0, 80)
        data = generate(seed, ticks)
        schema(data, ticks)
        assert generate(seed, ticks) == data
        assert generate(seed, 10**15)[:2] == data[:2]
        actual = direct(*data)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == literal(*data), (seed, ticks)

    # Two headings and five detail lines occupy 360 cells. The next four
    # renders span 810, 1440, 1950 and 2400 cells, in that order.
    state = (2, 5, 360)
    schedule = (
        ((1, 0, 0, 5), (0, 1, 0, 5), (30, 60, 1, 450)),
        ((1, 0, 0, 3), (0, 1, 0, 9), (30, 60, 1, 630)),
        ((1, 0, 0, 1), (0, 1, 0, 8), (30, 60, 1, 510)),
    )
    expected = (state, (7, 10, 1170), (10, 19, 2610), (11, 27, 4560), (16, 32, 6960))
    for t, result in enumerate(expected):
        assert literal(state, schedule, t) == direct(state, schedule, t) == result


def compose(after, before):
    columns = tuple(zip(*before))
    matrix = tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                   for row in after)
    assert all(0 <= x < 2**111 for row in matrix for x in row)
    return matrix


def check_large():
    for seed in (-94, 0, 8321):
        for ticks in (10**15 - 2, 10**15 - 1, 10**15):
            data = generate(seed, ticks)
            schema(data, ticks)
            state, schedule, _ = data
            orders, items, initial = state
            increments = tuple(s[2][3] for s in schedule)
            d0, d1, d2 = increments
            width_gain = sum(increments)
            cycles, rest = divmod(ticks, 3)

            # Every three previews form one term of an arithmetic series.
            total = initial + cycles * (3 * initial + 3 * d0 + 2 * d1 + d2)
            total += 3 * width_gain * cycles * (cycles - 1) // 2
            total += rest * (initial + cycles * width_gain) + sum((rest - i) * increments[i]
                                                                for i in range(rest))
            expected = tuple(state[i] + cycles * sum(s[i][3] for s in schedule)
                             + sum(s[i][3] for s in schedule[:rest]) for i in range(2)) + (total,)

            steps = tuple(s + ((0, 0, 0, 1),) for s in schedule)
            power = compose(steps[2], compose(steps[1], steps[0]))
            point = tuple((v,) for v in (orders, items, initial, 1))
            while cycles:
                if cycles & 1:
                    point = compose(power, point)
                cycles //= 2
                if cycles:
                    power = compose(power, power)
            for step in steps[:rest]:
                point = compose(step, point)
            assert tuple(row[0] for row in point) == expected + (1,)


if __name__ == "__main__":
    check_small()
    check_large()
