"""Independent checks for the photobooth hire ledger."""

from os.path import dirname
import sys

sys.path.insert(0, dirname(__file__))
from workload import direct, generate


def checked_data(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    assert data == generate(seed, n, horizon)
    length, events = data
    assert type(length) is int and length == horizon
    assert type(events) is tuple and len(events) == n
    for i, event in enumerate(events):
        assert type(event) is tuple and len(event) == 3
        assert all(type(value) is int for value in event)
        start, stop, units = event
        assert 0 <= start <= stop <= horizon
        assert 1 <= abs(units) <= 4
        if units < 0:
            assert i > 0
            booked, end, quantity = events[i-1]
            assert booked <= start and end == stop and quantity >= -units
    return data


def by_slot(horizon, events):
    assert horizon <= 800
    counts = {}
    for slot in range(horizon):
        busy = sum(q for a, b, q in events if a <= slot < b)
        assert busy >= 0
        counts[busy] = counts.get(busy, 0) + 1
    return tuple(sorted(counts.items()))


def hand_example():
    # Two booths, a rush add-on, a second hire, an early release,
    # an extension and a booking reversed in full.
    events = ((2, 10, 2), (4, 8, 1), (6, 14, 1), (8, 10, -1),
              (10, 14, 1), (4, 8, 2), (4, 8, -2), (5, 5, 1))
    # Successive two-slot blocks have loads 0, 2, 3, 4, 2, 2, 2, 0.
    expected = ((0, 4), (2, 8), (3, 2), (4, 2))
    assert direct(16, events) == by_slot(16, events) == expected


def check():
    hand_example()
    tested = 0
    for seed in (-31, 0, 1, 47, 1024, 10**30 + 9):
        for n in (0, 1, 2, 6, 13, 29, 41):
            for horizon in (0, 1, 2, 11, 24, 60, 96, 153, 672, 719):
                data = checked_data(seed, n, horizon)
                expected = by_slot(*data)
                result = direct(*data)
                assert type(result) is tuple and result == expected
                for pair in result:
                    assert type(pair) is tuple and len(pair) == 2
                    load, duration = pair
                    assert type(load) is type(duration) is int and duration > 0
                assert sum(d for _, d in result) == horizon
                assert sum(w*d for w, d in result) == sum((b-a)*w for a, b, w in data[1])
                tested += 1
    first = checked_data(44, 512, 10**15)[1]
    second = checked_data(45, 512, 10**15)[1]
    assert first != second
    assert any(w < 0 for _, _, w in first)
    assert any(a > 10**14 for a, _, _ in first)
    for n in (0, 1, 19, 2053):
        checked_data(-1, n, 10**15 - 1)
    assert tested >= 180
    print(tested, "small ledgers, hand totals and large time generation passed")


if __name__ == "__main__":
    check()
