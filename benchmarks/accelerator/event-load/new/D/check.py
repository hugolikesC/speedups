"""Check immutable logs, interval boundaries and exact duration totals."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def inspect(seed, n, horizon):
    case = generate(seed, n, horizon)
    assert type(case) is tuple and len(case) == 2
    assert case == generate(seed, n, horizon)
    h, events = case
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(x) is int for x in event)
        a, b, w = event
        assert 0 <= a <= b <= h and -1000000 <= w <= 1000000
        assert w and b - a <= 600
        if h:
            assert a < b
    return events


def independently(h, events):
    tally = {}
    for second in range(h):
        watts = sum(w for a, b, w in events if a <= second < b)
        tally[watts] = tally.get(watts, 0) + 1
    return tuple(sorted(tally.items()))


def check_small(h, events):
    measured = direct(h, events)
    assert type(measured) is tuple
    for entry in measured:
        assert type(entry) is tuple and len(entry) == 2
        assert all(type(x) is int for x in entry) and entry[1] > 0
    assert measured == independently(h, events)
    assert sum(d for _, d in measured) == h
    assert sum(w * d for w, d in measured) == sum(w * (b-a) for a, b, w in events)


def main():
    # Overlapping beams at second 7 give -40 + 30 + 24 = 14 watts.
    log = ((2, 13, -40), (3, 8, 30), (7, 12, 24), (12, 15, 16))
    answer = ((-40, 1), (-24, 1), (-16, 4), (-10, 4), (0, 2), (14, 1), (16, 2))
    assert direct(15, log) == independently(15, log) == answer
    balanced = log + ((0, 9, -24), (0, 9, 24), (15, 15, 5))
    assert direct(15, tuple(reversed(balanced))) == answer

    count = 0
    for h in (0, 1, 2, 3, 5, 7, 8, 13, 17, 19, 20, 21, 30, 47, 61, 90, 120, 241):
        for n in (0, 1, 2, 3, 4, 5, 6, 8, 11, 15, 22, 36):
            events = inspect(23 * count - 761, n, h)
            check_small(h, events)
            count += 1

    h = 10**15
    assert inspect(9, 0, h) == ()
    long_log = inspect(304, 512, h)
    assert long_log != inspect(305, 512, h)
    assert max(b for _, b, _ in long_log) > 10**12
    assert any(w < 0 for _, _, w in long_log)
    assert any(w > 0 for _, _, w in long_log)
    neighbours = tuple(zip(long_log, long_log[1:]))
    assert any(a < c < d < b and w < 0 < v
               for (a, b, w), (c, d, v) in neighbours)
    assert any(a < c < b < d and min(w, v) > 0
               for (a, b, w), (c, d, v) in neighbours)
    assert any(d < a for (a, _, _), (_, d, _) in neighbours)
    print(count, "tiny schedules and long-window generation checks passed")


if __name__ == "__main__":
    main()
