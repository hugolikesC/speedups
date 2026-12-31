"""Verify the ledger schema and compare two independent hourly calculations."""

from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def per_hour(horizon, events):
    histogram = {}
    for hour in range(horizon):
        charge = sum(rate for a, b, rate in events if a <= hour < b)
        histogram[charge] = histogram.get(charge, 0) + 1
    return tuple(sorted(histogram.items()))


def ledger(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    h, events = data
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    assert data == generate(seed, n, horizon)
    for i, entry in enumerate(events):
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(field) is int for field in entry)
        start, end, rate = entry
        assert 0 <= start <= end <= h
        assert h == 0 or start < end
        assert 0 < abs(rate) <= 1000000
        if rate < 0:
            assert i > 0
            a, b, charge = events[i - 1]
            assert a < start and b == end and charge == -rate
            assert 1 <= end - start <= 3
        else:
            assert (start // 24) % 7 < 5
    return data


def check_small(data):
    h, events = data
    result = direct(h, events)
    assert type(result) is tuple and result == per_hour(h, events)
    assert all(type(p) is tuple and len(p) == 2
               and type(p[0]) is int and type(p[1]) is int and p[1] > 0
               for p in result)
    assert sum(hours for _, hours in result) == h
    assert sum(rate * hours for rate, hours in result) == sum(
        (b - a) * rate for a, b, rate in events
    )


def main():
    # Four hours at 300, one at 440, four at 140 and one idle hour.
    example = (10, ((0, 6, 300), (4, 9, 140), (5, 6, -300)))
    assert direct(*example) == ((0, 1), (140, 4), (300, 4), (440, 1))
    check_small(example)
    check_small((0, ((0, 0, 1),)))
    check_small((8, ((5, 8, -2), (0, 5, -2), (1, 4, 5), (1, 4, -5))))

    for h in (0, 1, 2, 23, 24, 25, 119, 120, 121, 167, 168, 169):
        for n in (0, 1, 2, 18):
            check_small(ledger(h - n, n, h))
    rng = Random(318)
    for _ in range(240):
        check_small(ledger(rng.randrange(10**9), rng.randrange(45), rng.randrange(340)))

    # Validate the large calendar without allocating an hourly timeline.
    h = 10**15
    data = ledger(123, 800, h)
    assert data != ledger(124, 800, h)
    assert any(rate < 0 for _, _, rate in data[1])
    assert any(start > h // 2 for start, _, _ in data[1])
    assert any(end - start > 72 for start, end, _ in data[1])
    print("Crane billing checks passed.")


if __name__ == "__main__":
    main()
