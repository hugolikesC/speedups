"""Check the ferry generator, tick conversions and direct histogram."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(case, n, horizon):
    assert type(case) is tuple and len(case) == 2
    ticks, rows = case
    assert type(ticks) is int and ticks == horizon
    assert type(rows) is tuple and len(rows) == n
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        a, b, crew = row
        assert 0 <= a <= b <= horizon
        assert -1000000 <= crew <= 1000000
        if crew < 0:
            assert i > 0 and rows[i - 1] == (a, b, -crew)


def count_by_tick(horizon, events):
    totals = {}
    for tick in range(horizon):
        people = sum(w for start, end, w in events if start <= tick < end)
        totals[people] = totals.get(people, 0) + 1
    return tuple(sorted(totals.items()))


def check():
    # Two idle ticks, four with just the crew of three, four with a
    # single dock worker and two with both boarding workers. The group
    # cancellation frees two workers for the exact period booked.
    orders = ((1, 11, 3), (2, 4, 2), (4, 6, 1), (6, 8, 1), (6, 8, 2), (6, 8, -2))
    assert direct(12, orders) == ((0, 2), (3, 4), (4, 4), (5, 2))
    assert direct(4, ((1, 3, -2), (0, 0, 1))) == ((-2, 2), (0, 2))
    for seed in (-9, 0, 1, 2, 19, 2**63 + 1):
        for n in (0, 1, 2, 3, 4, 7, 12, 18, 35, 99, 143, 144, 145, 289):
            for horizon in (0, 1, 7, 32, 93):
                case = generate(seed, n, horizon)
                validate(case, n, horizon)
                assert case == generate(seed, n, horizon)
                expected = count_by_tick(*case)
                result = direct(*case)
                assert type(result) is tuple and result == expected
                assert all(type(p) is tuple and len(p) == 2
                           and all(type(x) is int for x in p) for p in result)
                assert sum(d for _, d in result) == horizon
                assert all(load >= 0 and duration > 0 for load, duration in result)

    n = 721
    days = (n + 143) // 144
    minutes = days * 1440
    horizon = 10**15
    base = generate(5, n, minutes)
    large = generate(5, n, horizon)
    validate(base, n, minutes)
    validate(large, n, horizon)
    assert large == generate(5, n, horizon)
    assert large != generate(6, n, horizon)
    assert any(w < 0 for a, b, w in large[1])
    assert large[1] == tuple((a * horizon // minutes, b * horizon // minutes, w)
                             for a, b, w in base[1])
    for day in range(days):
        roster = base[1][day * n // days:(day + 1) * n // days]
        assert all(day * 1440 < a < b < (day + 1) * 1440 for a, b, _ in roster)
        assert len({crew for _, _, crew in roster}) >= 3


if __name__ == "__main__":
    check()
