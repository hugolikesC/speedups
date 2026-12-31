"""Small exact comparisons and checks on the scaled recording clock."""

from itertools import groupby
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_schema(args, n, horizon):
    assert type(args) is tuple and len(args) == 2
    h, events = args
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        a, b, seats = event
        assert all(type(x) is int for x in event)
        assert 0 <= a <= b <= h
        assert 0 < abs(seats) <= 1000000


def tick_reference(horizon, events):
    balances = []
    for tick in range(horizon):
        total = 0
        for enter, leave, seats in events:
            if enter <= tick < leave:
                total += seats
        balances.append(total)
    balances.sort()
    return tuple((level, len(list(group))) for level, group in groupby(balances))


def compare(horizon, events):
    result = direct(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
        assert pair[1] > 0
    assert result == tick_reference(horizon, events)
    assert sum(d for _, d in result) == horizon
    assert sum(load * d for load, d in result) == sum((b - a) * w for a, b, w in events)
    return result


def worked_example():
    # Tick balances are 0, 36, -6, -6, 43, -29, 49, 0.
    # At tick five the 36 inbound seats leave as 36 outbound seats enter.
    trips = ((1, 5, 36), (2, 6, -42), (4, 7, 49), (5, 6, -36))
    expected = ((-29, 1), (-6, 2), (0, 2), (36, 1), (43, 1), (49, 1))
    assert compare(8, trips) == expected
    assert compare(4, ((0, 4, -42), (0, 4, 42), (1, 1, 40))) == ((0, 4),)
    assert compare(5, ((0, 5, -36),) * 2) == ((-72, 5),)


def check_long_clock():
    data = generate(471, 4096, 10**15)
    check_schema(data, 4096, 10**15)
    assert data == generate(471, 4096, 10**15)
    assert data != generate(472, 4096, 10**15)
    rows = data[1]
    assert any(w > 0 for _, _, w in rows) and any(w < 0 for _, _, w in rows)
    assert all(0 < a < b < 10**15 for a, b, _ in rows)
    assert any(a[0] > b[0] for a, b in zip(rows, rows[1:]))
    latest = 0
    overlap = gap = False
    for a, b, _ in sorted(rows):
        if a < latest:
            overlap = True
        if latest and a > latest:
            gap = True
        latest = max(latest, b)
    assert overlap and gap


if __name__ == "__main__":
    worked_example()
    count = 0
    for seed in (-11, 0, 1, 83, 2**61 + 3):
        for n in (0, 1, 2, 5, 6, 14, 31, 79, 106):
            for horizon in (0, 1, 3, 12, 56):
                data = generate(seed, n, horizon)
                check_schema(data, n, horizon)
                assert data == generate(seed, n, horizon)
                compare(*data)
                count += 1
    check_long_clock()
    print(count, "tiny comparisons and all other checks passed")
