"""Check the queue generator and independently count parties on each tick."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def checked_input(seed, n, horizon):
    case = generate(seed, n, horizon)
    assert case == generate(seed, n, horizon)
    assert type(case) is tuple and len(case) == 2
    length, events = case
    assert type(length) is int and length == horizon
    assert type(events) is tuple and len(events) == n
    for record in events:
        assert type(record) is tuple and len(record) == 3
        assert all(type(x) is int for x in record)
        a, b, people = record
        assert 0 <= a <= b <= horizon and 1 <= people <= 6
    return events


def verify(horizon, events):
    counts = [sum(size for a, b, size in events if a <= t < b)
              for t in range(horizon)]
    expected = tuple((k, counts.count(k)) for k in sorted(set(counts)))
    actual = direct(horizon, events)
    assert type(actual) is tuple and actual == expected
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair) and pair[1] > 0
    assert sum(span for _, span in actual) == horizon
    assert sum(k * span for k, span in actual) == sum((b-a)*size for a, b, size in events)


def main():
    # Counts at ticks 0 through 9 are 0, 2, 2, 5, 5, 4, 3, 0, 0, 0.
    hand = ((3, 7, 3), (5, 6, 1), (1, 5, 2), (6, 6, 4))
    assert direct(10, hand) == ((0, 4), (2, 2), (3, 1), (4, 1), (5, 2))
    verify(10, hand)
    verify(11, ((0, 4, -2), (4, 10, 3), (4, 10, 3), (5, 11, -6)))
    checks = 0
    for seed in (-21, 0, 13, 37, 101, 9001):
        for n in (0, 1, 3, 8, 19, 55, 107, 192):
            for horizon in (0, 1, 9, 37, 82, 119):
                verify(horizon, checked_input(seed, n, horizon))
                checks += 1
    assert checks >= 180

    # Both timestamp resolutions represent exactly the same sales calendar.
    fine = checked_input(529, 1800, 10**15)
    coarse = checked_input(529, 1800, 100)
    assert tuple((a // 10**13, b // 10**13, p) for a, b, p in fine) == coarse
    assert any(a == b for a, b, _ in fine) and any(a < b for a, b, _ in fine)
    assert any(first[0] > second[0] for first, second in zip(fine, fine[1:]))
    assert len({p for _, _, p in fine}) == 6
    assert generate(530, 1800, 10**15)[1] != fine
    verify(100, coarse)
    print(checks, "tiny cases, hand counts and two report resolutions verified")


if __name__ == "__main__":
    main()
