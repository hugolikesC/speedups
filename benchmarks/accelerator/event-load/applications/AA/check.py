"""Small independent occupancy checks plus large-timestamp generation."""

from itertools import groupby
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def schema(data, n, horizon):
    assert type(data) is tuple and len(data) == 2
    end, events = data
    assert type(end) is int and end == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(field) is int for field in event)
        a, b, count = event
        assert 0 <= a <= b <= end and 1 <= count <= 4
    if events:
        assert max(b for _, b, _ in events) == end


def independent(horizon, events):
    assert horizon <= 200
    samples = [sum(k for a, b, k in events if a <= t < b) for t in range(horizon)]
    return tuple((load, len(tuple(group))) for load, group in groupby(sorted(samples)))


def verify(horizon, events):
    assert horizon <= 200
    actual = direct(horizon, events)
    assert type(actual) is tuple
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair) and pair[1] > 0
    assert actual == independent(horizon, events)
    assert sum(width for _, width in actual) == horizon
    assert sum(k * width for k, width in actual) == sum((b - a) * k for a, b, k in events)
    return actual


def by_hand():
    # A two-engine job hands off to one engine at tick 6. A second
    # bank contributes three during ticks 4 through 7. The zero-length
    # booking contributes nothing at the handoff.
    events = ((1, 6, 2), (6, 9, 1), (4, 8, 3), (10, 12, 1), (6, 6, 4))
    assert verify(14, events) == ((0, 4), (1, 3), (2, 3), (4, 2), (5, 2))
    assert verify(6, ((0, 4, -2), (2, 6, 2))) == ((-2, 2), (0, 2), (2, 2))
    assert verify(2, ((0, 2, 4), (0, 2, 4), (0, 2, -8))) == ((0, 2),)
    assert verify(0, ((0, 0, 3),)) == ()


def check():
    by_hand()
    tested = 0
    for seed in (-91, 0, 1, 5, 71, 126, 10**25 + 19):
        for n in (0, 1, 2, 5, 13, 31, 60):
            for horizon in (0, 1, 2, 8, 19, 57, 132):
                data = generate(seed, n, horizon)
                assert data == generate(seed, n, horizon)
                schema(data, n, horizon)
                result = verify(*data)
                assert all(0 <= level <= 7 for level, _ in result)
                tested += 1
    assert tested == 343

    # Only generate at high resolution. Coarsening both boundaries must
    # reproduce the lower resolution schedule, even when jobs disappear.
    long = generate(93, 307, 10**15)
    schema(long, 307, 10**15)
    assert long == generate(93, 307, 10**15)
    assert long != generate(94, 307, 10**15)
    events = long[1]
    assert {k for _, _, k in events} == {1, 2, 3, 4}
    assert any(a == d for (_, a, _), (d, _, _) in zip(events, events[1:]))
    assert any(a > b for (a, _, _), (b, _, _) in zip(events, events[1:]))
    coarse = tuple((a // 10**13, b // 10**13, k) for a, b, k in events)
    assert (100, coarse) == generate(93, 307, 100)
    assert verify(100, coarse)[0][0] == 0
    print("343 tiny schedules, hand calculations and large-time generation passed")


if __name__ == "__main__":
    check()
