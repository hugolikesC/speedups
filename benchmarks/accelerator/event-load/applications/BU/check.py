"""Check the overnight ledger against individual quarter-hour observations."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def by_tick(horizon, events):
    histogram = {}
    for t in range(horizon):
        count = sum(load for a, b, load in events if a <= t < b)
        histogram[count] = histogram.get(count, 0) + 1
    return tuple(sorted(histogram.items()))


def check_schema(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    actual, events = data
    assert type(actual) is int and actual == horizon
    assert type(events) is tuple and len(events) == n
    assert data == generate(seed, n, horizon)
    for i, row in enumerate(events):
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
        a, b, load = row
        assert 0 <= a <= b <= horizon and b - a <= 170
        assert 1 <= abs(load) <= 24
        if load > 0:
            assert a % 96 < 24
            assert b == horizon or (56 <= b % 96 <= 74 and b % 2 == 0)
        else:
            # A batch has at most 11 bookings and one amendment per booking.
            recent = events[max(0, i - 21):i]
            assert any(left <= a and right == b and bins >= -load
                       and ((left == a and bins == -load) or 0 < b - a <= 8)
                       for left, right, bins in recent)
    return data


def hand_example():
    # Four bins from 17:00 and two more from 19:00 give six until 07:00.
    # One leaves early. The others leave in groups at 08:00 and 09:00.
    events = ((4, 64, 4), (12, 68, 2), (60, 64, -1), (8, 64, 3), (8, 64, -3))
    expected = ((0, 12), (2, 4), (4, 8), (5, 4), (6, 48))
    assert direct(76, events) == expected == by_tick(76, events)
    assert direct(0, ((0, 0, 3),)) == ()
    assert direct(6, ()) == ((0, 6),)
    assert direct(6, ((0, 3, 1), (3, 6, 1), (4, 4, -1))) == ((1, 6),)


def check_small():
    horizons = (0, 1, 2, 5, 12, 23, 24, 25, 48, 56, 64, 73, 74, 75,
                95, 96, 97, 121, 153, 170, 192, 263)
    for i, horizon in enumerate(horizons):
        for j in range(14):
            seed = 503 * (j - 5) + i
            n = (11 * j + 7 * i) % 47
            data = check_schema(seed, n, horizon)
            assert data[1] == generate(seed, n + 4, horizon)[1][:n]
            answer = direct(*data)
            assert type(answer) is tuple
            assert answer == by_tick(*data), (seed, n, horizon)
            for pair in answer:
                assert type(pair) is tuple and len(pair) == 2
                assert type(pair[0]) is type(pair[1]) is int
                assert pair[0] >= 0 and pair[1] > 0
            assert sum(t for _, t in answer) == horizon
            assert sum(k * t for k, t in answer) == sum((b - a) * k for a, b, k in data[1])


def check_long_calendar():
    horizon = 10**15
    assert check_schema(3, 0, horizon) == (horizon, ())
    _, events = check_schema(91, 2048, horizon)
    assert events != generate(92, 2048, horizon)[1]
    assert any(a > horizon // 2 for a, _, _ in events)
    assert any(b - a > 96 for a, b, _ in events)
    assert any(w < 0 and b - a > 8 for a, b, w in events)
    assert any(w < 0 and 0 < b - a <= 8 for a, b, w in events)
    assert len({w for _, _, w in events if w > 0}) > 1


if __name__ == "__main__":
    hand_example()
    check_small()
    check_long_calendar()
