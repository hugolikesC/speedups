"""Independent minute checks for the booth reservation ledger."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def inspect(seed, n, horizon):
    batch = generate(seed, n, horizon)
    assert type(batch) is tuple and len(batch) == 2
    h, events = batch
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    assert batch == generate(seed, n, horizon)
    for item in events:
        assert type(item) is tuple and len(item) == 3
        assert all(type(v) is int for v in item)
        a, b, rate = item
        assert 0 <= a <= b <= h and -10**6 <= rate <= 10**6
        assert rate in (-6, -5, -4, -3, -2, -1, 2, 3, 5)
        if h:
            assert 0 < b - a <= 120
            assert a // 720 == (b - 1) // 720
    return events


def by_minute(horizon, events):
    result = {}
    for minute in range(horizon):
        net = sum(rate for a, b, rate in events if a <= minute < b)
        result[net] = result.get(net, 0) + 1
    return tuple(sorted(result.items()))


def compare(horizon, events):
    result = direct(horizon, events)
    assert type(result) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 and pair[1] > 0
               and all(type(value) is int for value in pair) for pair in result)
    assert result == by_minute(horizon, events)
    assert sum(d for _, d in result) == horizon
    assert sum(rate * d for rate, d in result) == sum((b - a) * w for a, b, w in events)


def main():
    # Minutes 0 and 11 are idle. The discounted rate is two, rising to
    # four during the overlap. Minute 8 costs seven, then two earn a credit.
    example = ((1, 8, 3), (1, 8, -1), (4, 9, 2), (8, 11, 5), (9, 11, -6))
    hand = ((-1, 2), (0, 2), (2, 3), (4, 4), (7, 1))
    assert direct(12, example) == hand == by_minute(12, example)
    assert direct(12, example + ((2, 9, 3), (2, 9, -3), (5, 5, 5))) == hand

    tiny = 0
    for h in (0, 1, 2, 4, 8, 14, 15, 16, 29, 30, 31, 45, 59, 60, 61, 90, 119, 150):
        for n in (0, 1, 2, 3, 4, 5, 7, 9, 12, 15, 24, 37):
            events = inspect(17 * tiny - 1001, n, h)
            compare(h, events)
            tiny += 1

    for h in (719, 720, 721, 1440, 5041, 10799):
        compare(h, inspect(29, 21, h))

    horizon = 10**15
    assert inspect(1, 0, horizon) == ()
    large = inspect(33, 768, horizon)
    assert large != inspect(34, 768, horizon)
    assert max(a for a, _, _ in large) > 10**12
    entries = set(large)
    assert any((a + 5040, b + 5040, 5) in entries for a, b, r in large if r == 5)
    assert any((a, b, -r) in entries for a, b, r in large if r > 0)
    assert any((a + 10, b, 2) in entries for a, b, r in large if r == 5)
    assert any(r == -6 for _, _, r in large)
    print(tiny, "tiny cases, hand totals, calendar boundaries and large generation passed")


if __name__ == "__main__":
    main()
