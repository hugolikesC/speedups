"""Check concert calendars and independently count room occupancy."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def calendar(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    assert data == generate(seed, n, horizon)
    end, events = data
    assert type(end) is int and end == horizon
    assert type(events) is tuple and len(events) == n
    for i, row in enumerate(events):
        assert type(row) is tuple and len(row) == 3
        a, b, people = row
        assert type(a) is type(b) is type(people) is int
        assert 0 <= a <= b <= horizon and -1000000 <= people <= 1000000
        if people < 0:
            assert i > 0
            entry, exit_time, party = events[i - 1]
            assert entry <= a <= b <= exit_time and -people <= party
    return data


def per_tick(horizon, events):
    durations = {}
    for t in range(horizon):
        people = sum(weight for a, b, weight in events if a <= t < b)
        assert people >= 0
        durations[people] = durations.get(people, 0) + 1
    return tuple(sorted(durations.items()))


def compare(horizon, events):
    actual = direct(horizon, events)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int
        assert row[0] >= 0 and row[1] > 0
    assert actual == per_tick(horizon, events)
    assert sum(duration for _, duration in actual) == horizon
    assert sum(level * duration for level, duration in actual) == sum(
        people * (b - a) for a, b, people in events
    )


def main():
    # Counts by tick are 0, 2, 5, 5, 3, 3, 6, 6, 2, 0. The lobby pair
    # returns exactly when another person enters for the second set.
    example = ((1, 9, 2), (2, 8, 3), (4, 6, -2), (6, 8, 1))
    assert direct(10, example) == ((0, 2), (2, 2), (3, 2), (5, 2), (6, 2))
    compare(10, example)
    compare(0, ())
    compare(11, ())
    compare(7, ((1, 6, 2), (1, 6, 2), (2, 5, -2), (4, 4, 5)))

    for i in range(240):
        compare(*calendar(31 * i - 701, 17 * i % 49, 11 * i % 41))
    compare(*calendar(17, 900, 218))
    assert generate(1, 48, 360) != generate(2, 48, 360)

    # Generate a large clock without allocating or walking its ticks.
    horizon, events = calendar(2**50 + 421, 1200, 10**15)
    assert any(people < 0 for _, _, people in events)
    assert len({people for _, _, people in events if people > 0}) > 1
    end = sessions = 0
    for a, b, people in sorted(events):
        if people > 0 and a < b:
            if a > end:
                sessions += 1
            end = max(end, b)
    assert sessions >= 2 and end < horizon
    print("Verified the hand example, 240 small calendars, multiple shows and large-time generation")


if __name__ == "__main__":
    main()
