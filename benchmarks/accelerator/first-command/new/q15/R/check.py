"""Check the literal calendar against simultaneous integer row updates."""

from itertools import cycle, islice
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(state, schedule, ticks):
    for rows in islice(cycle(schedule), ticks):
        vector = state + (1,)
        state = tuple(sum(x*y for x, y in zip(row, vector)) for row in rows)
    return state


def vector(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in values)


def validate(seed, ticks):
    data = generate(seed, ticks)
    assert type(data) is tuple and len(data) == 3
    state, schedule, count = data
    assert type(count) is int and count == ticks and 0 <= count <= 10**15
    vector(state, 6)
    assert type(schedule) is tuple and len(schedule) == 7
    for step in schedule:
        assert type(step) is tuple and len(step) == 6
        for row in step:
            vector(row, 7)
    assert tuple(day[3][0] for day in schedule) == (1, 0, 1, 0, 1, 0, 0)
    assert data == generate(seed, ticks)
    assert (state, schedule) == generate(seed, 10**15)[:2]
    got = direct(*data)
    assert type(got) is tuple and len(got) == 6
    assert all(type(v) is int for v in got)
    assert got == evaluate(*data), (seed, ticks, got)


def hand_example():
    # Monday sends 24 reserved pallets and 2 late arrivals. The remaining
    # 15 plus 12 new pallets incur 27 overnight fees of 18 cents.
    # Tuesday adds 18 pallets. Wednesday sends 27 plus one late arrival.
    expected = (
        (24, 11, 4, 45, 194, 147492),
        (17, 8, 2, 71, 221, 231178),
        (27, 13, 5, 71, 266, 231988),
        (20, 9, 1, 99, 296, 326328),
    )
    for ticks, answer in enumerate(expected):
        case = generate(0, ticks)
        assert direct(*case) == evaluate(*case) == answer


def week_shape(seed):
    _, days, _ = generate(seed, 0)
    base = evaluate((0,)*6, days, 7)
    for j in range(6):
        unit = tuple(int(i == j) for i in range(6))
        result = evaluate(unit, days, 7)
        assert result[:3] == base[:3]
        if j >= 3:
            assert result == tuple(a+b for a, b in zip(base, unit))
    # The second week's ledger increments repeat after the stock settles.
    w2 = evaluate(base, days, 7)
    w3 = evaluate(w2, days, 7)
    assert all(d-c == c-b for b, c, d in zip(base, w2, w3))


def main():
    hand_example()
    for seed in (0, 1, -1, 2**24-1, -(2**120)+17):
        week_shape(seed)
        for ticks in (0, 1, 2, 4, 5, 6, 7, 8, 13, 14, 15, 21, 22):
            validate(seed, ticks)
    rng = Random(915031)
    for _ in range(240):
        validate(rng.randrange(-(2**56), 2**56), rng.randrange(64))
    print("Checks passed")


if __name__ == "__main__":
    main()
