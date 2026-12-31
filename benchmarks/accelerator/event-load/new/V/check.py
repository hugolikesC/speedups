"""Check generated calendars and compare the ledger scan with daily sums."""

import sys
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inputs(seed, n, horizon):
    result = generate(seed, n, horizon)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, horizon)
    days, events = result
    assert type(days) is int and days == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(v) is int for v in event)
        a, b, change = event
        assert 0 <= a <= b <= horizon and (a < b or horizon == 0)
        assert -1000000 <= change <= 1000000 and change != 0
    return result


def literal(horizon, events):
    days = []
    for day in range(horizon):
        days.append(sum(c for a, b, c in events if a <= day < b))
    return tuple((staff, len(list(group))) for staff, group in groupby(sorted(days)))


def short_calendars():
    cases = 0
    for seed in (0, 1, 77, -137, 2**61 + 1):
        for n in (0, 1, 2, 4, 9, 24, 56):
            for days in (0, 1, 2, 5, 6, 7, 8, 13, 28, 69):
                data = inputs(seed, n, days)
                answer = direct(*data)
                assert type(answer) is tuple
                for pair in answer:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(v) is int for v in pair) and pair[1] > 0
                assert answer == literal(*data)
                assert sum(count for _, count in answer) == days
                expected = sum((b - a) * d for a, b, d in data[1])
                assert sum(level * width for level, width in answer) == expected
                cases += 1
    assert cases == 350


def examples():
    # Daily changes are 0, -3, -1, -1, 1, 2, 2, -2, -2.
    roster = ((1, 5, -3), (2, 5, 2), (4, 7, 2), (7, 9, -2))
    assert direct(9, roster) == ((-3, 1), (-2, 2), (-1, 2), (0, 1), (1, 1), (2, 2))
    assert direct(5, ((0, 3, -1), (0, 3, 1), (5, 5, -4))) == ((0, 5),)
    assert direct(4, ((2, 4, -2), (0, 2, -2))) == ((-2, 4),)
    assert direct(0, ((0, 0, 8),)) == ()


def long_calendars():
    horizon = 10**15
    inputs(2, 0, horizon)
    _, events = inputs(91, 327, horizon)
    assert events != inputs(77, 327, horizon)[1]
    assert max(stop for _, stop, _ in events) > 2**49
    assert min(change for _, _, change in events) < 0 < max(change for _, _, change in events)
    assert all(stop - start <= 15 for start, stop, _ in events)


if __name__ == "__main__":
    examples()
    short_calendars()
    long_calendars()
