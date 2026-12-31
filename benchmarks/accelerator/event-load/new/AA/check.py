"""Independent tick-by-tick controls for the dispatch histogram."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def sample(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    limit, events = data
    assert type(limit) is int and limit == horizon
    assert type(events) is tuple and len(events) == n
    for record in events:
        assert type(record) is tuple and len(record) == 3
        assert all(type(x) is int for x in record)
        a, b, load = record
        assert 0 <= a <= b <= horizon
        assert 0 < abs(load) <= 10**6
    assert data == generate(seed, n, horizon)
    return events


def verify(horizon, events):
    histogram = {}
    for tick in range(horizon):
        balance = sum(load for a, b, load in events if a <= tick < b)
        histogram[balance] = histogram.get(balance, 0) + 1
    result = direct(horizon, events)
    assert type(result) is tuple and result == tuple(sorted(histogram.items()))
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair) and pair[1] > 0
    assert sum(length for _, length in result) == horizon
    assert sum(value*length for value, length in result) == sum((b-a)*w for a, b, w in events)


def main():
    # Tick balances are 0, -3, -1, -1, 2, 0, 0, 0, -2, -2, 0, 0.
    hand = ((1, 10, -3), (8, 10, 1), (4, 8, 3), (2, 5, 2), (8, 8, 2))
    assert direct(12, hand) == ((-3, 1), (-2, 2), (-1, 2), (0, 6), (2, 1))
    verify(12, hand)
    verify(8, ((0, 8, -2), (0, 5, 1), (0, 5, 1), (5, 8, 2)))
    checked = 0
    for seed in (-7, 0, 8, 23, 91, 1009):
        for n in (0, 1, 2, 3, 8, 9, 39, 40, 41, 83):
            for horizon in (0, 1, 13, 120, 241):
                verify(horizon, sample(seed, n, horizon))
                checked += 1
    assert checked >= 180

    # At 26 shifts the native calendar has exactly 3120 slots. Stretch its
    # endpoints analytically, without allocating a large tick array.
    slots = 26 * 120
    small = sample(712, 1023, slots)
    high = sample(712, 1023, 10**15)
    assert tuple((a * 10**15 // slots, b * 10**15 // slots, w)
                 for a, b, w in small) == high
    assert all(a < b for a, b, _ in high)
    assert any(w < 0 for _, _, w in high) and any(w > 0 for _, _, w in high)
    assert high != generate(713, 1023, 10**15)[1]
    print(checked, "small cases, hand counts and large timestamp checks passed")


if __name__ == "__main__":
    main()
