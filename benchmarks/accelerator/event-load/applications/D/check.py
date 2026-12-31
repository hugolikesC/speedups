"""Check half-open stays, overflow credits and resolution changes."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked(seed, n, horizon):
    job = generate(seed, n, horizon)
    assert type(job) is tuple and job == generate(seed, n, horizon)
    size, events = job
    assert type(size) is int and size == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(v) is int for v in event)
        a, b, load = event
        assert 0 <= a <= b <= horizon
        assert -1_000_000 <= load <= 1_000_000
    return job


def enumerate_ticks(horizon, events):
    durations = {}
    for t in range(horizon):
        level = sum(w for a, b, w in events if a <= t < b)
        durations[level] = durations.get(level, 0) + 1
    return tuple(sorted(durations.items()))


def small(job):
    actual = direct(*job)
    assert type(actual) is tuple and actual == enumerate_ticks(*job)
    for row in actual:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert sum(length for _, length in actual) == job[0]


def main():
    # Two cars and a group overlap. One arrival replaces a departure
    # at tick seven. Only the borrowed bays remain at tick ten.
    stays = ((2, 7, 1), (3, 9, 2), (7, 10, 1), (5, 11, -2), (9, 9, 5))
    expected = ((-2, 1), (-1, 1), (0, 3), (1, 5), (3, 2))
    assert direct(12, stays) == expected == enumerate_ticks(12, stays)
    small((8, ((0, 8, 5), (0, 8, -5))))
    small((0, ()))
    for i in range(252):
        n = (0, 1, 2, 3, 6, 17, 18, 43, 75)[i % 9]
        horizon = (0, 1, 2, 8, 21, 48, 97)[i % 7]
        small(checked(i - 89, n, horizon))

    for n in (539, 540, 541, 1090):
        minutes = 1440 * ((n + 539) // 540)
        _, records = checked(563, n, minutes)
        assert any(w > 0 for _, _, w in records)
        assert any(w < 0 for _, _, w in records)
        for ticks in (1, 33, 10**15 - 1, 10**15):
            _, events = checked(563, n, ticks)
            for (a, b, w), (start, stop, weight) in zip(records, events):
                assert w == weight
                if w > 0:
                    assert start * minutes <= a * ticks < (start + 1) * minutes
                    assert (stop - 1) * minutes < b * ticks <= stop * minutes
                else:
                    assert (start - 1) * minutes < a * ticks <= start * minutes
                    if stop > start:
                        assert stop * minutes <= b * ticks < (stop + 1) * minutes
                    else:
                        assert b * ticks < (start + 1) * minutes
    assert generate(5, 100, 1440) != generate(6, 100, 1440)


if __name__ == "__main__":
    main()
