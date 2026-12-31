"""Validate the booking log and count each tick from active records."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, horizon):
    assert type(data) is tuple and len(data) == 2
    length, events = data
    assert type(length) is int and length == horizon and 0 <= length <= 10**15
    assert type(events) is tuple and len(events) == n and 0 <= n <= 200000
    for record in events:
        assert type(record) is tuple and len(record) == 3
        assert all(type(v) is int for v in record)
        a, b, people = record
        assert 0 <= a <= b <= length and 0 < abs(people) <= 10**6


def literal(length, events):
    durations = {}
    for tick in range(length):
        available = sum(v for a, b, v in events if a <= tick < b)
        durations[available] = durations.get(available, 0) + 1
    return tuple(sorted(durations.items()))


def small(seed, n, horizon):
    data = generate(seed, n, horizon)
    schema(data, n, horizon)
    assert generate(seed, n, horizon) == data
    result = direct(*data)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert sum(t for _, t in result) == horizon
    assert sum(level*t for level, t in result) == sum((b-a)*v for a, b, v in data[1])
    assert result == literal(*data)


def long_log(seed, n):
    # Generation only. Compare two resolutions of the same calendar.
    horizon = 10**15
    minutes = ((n+35)//36)*1440
    data = generate(seed, n, horizon)
    raw = generate(seed, n, minutes)
    schema(data, n, horizon)
    schema(raw, n, minutes)
    assert generate(seed, n, horizon) == data
    start = stop = None
    for record, scaled in zip(raw[1], data[1]):
        a, b, qty = record
        x, y, load = scaled
        assert load == qty
        assert abs(x*minutes - a*horizon) <= minutes//2
        assert abs(y*minutes - b*horizon) <= minutes//2
        if qty > 0:
            start, stop = a, b
            assert stop-start == 480 and 5 <= qty <= 10
        else:
            assert start is not None and start <= a < b <= stop
    if n >= 200:
        assert generate(seed+1, n, horizon) != data
        assert len({qty for _, _, qty in raw[1]}) >= 8


def main():
    # The ten one-tick balances are 0, 5, 2, 2, -2, -2, -1, 1, 5, 0.
    records = ((1, 9, 5), (2, 6, -3), (4, 8, -4), (6, 7, -2))
    expected = ((-2, 2), (-1, 1), (0, 2), (1, 1), (2, 2), (5, 2))
    assert direct(10, records) == expected == literal(10, records)
    assert direct(6, ((0, 6, 7), (0, 6, -7), (3, 3, 4))) == ((0, 6),)
    assert direct(0, ()) == ()
    sizes = (0, 1, 2, 3, 4, 5, 7, 8, 9, 11, 12, 13, 24, 34, 35, 36, 37, 39, 71, 72, 73, 113)
    horizons = (0, 1, 2, 3, 5, 9, 12, 27, 40, 51, 78, 97, 154)
    for i, n in enumerate(sizes):
        for j, horizon in enumerate(horizons):
            small((31*i+j)*(-1)**j, n, horizon)
    for seed, n in ((1, 0), (5, 1), (-91, 36), (27, 253), (2**80+11, 4087)):
        long_log(seed, n)
    print("Checks passed")


if __name__ == "__main__":
    main()
