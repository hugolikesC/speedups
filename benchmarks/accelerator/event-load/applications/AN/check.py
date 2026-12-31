"""Independent samples and checks of the scheduled transfer window."""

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
        assert all(type(value) is int for value in event)
        begin, end, weight = event
        assert 0 <= begin <= end <= horizon
        assert 3 <= abs(weight) <= 14
    return job


def literal(horizon, events):
    bins = {}
    for tick in range(horizon):
        level = sum(w for left, right, w in events if left <= tick < right)
        bins[level] = bins.get(level, 0) + 1
    return tuple(sorted(bins.items()))


def check_small(size, events):
    out = direct(size, events)
    assert type(out) is tuple and out == literal(size, events)
    for row in out:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert sum(t for _, t in out) == size
    assert sum(w * t for w, t in out) == sum(w * (b - a) for a, b, w in events)


def main():
    # Observations are 0, 8, 10, 5, 3, 0, -5, 0. At tick five the
    # late five-wagon group offsets five wagons already handed off early.
    sample = ((1, 5, 8), (3, 7, -5), (5, 6, 5), (2, 4, 2), (6, 6, 9))
    expected = ((-5, 1), (0, 3), (3, 1), (5, 1), (8, 1), (10, 1))
    assert direct(8, sample) == expected == literal(8, sample)
    for i in range(252):
        n = (0, 1, 2, 3, 7, 12, 22, 39, 76)[i % 9]
        horizon = (0, 1, 2, 15, 54, 90, 175)[i % 7]
        check_small(*checked(527 - 7*i, n, horizon))

    for seed in (-38, 0, 177):
        _, fine = checked(seed, 1200, 10**15)
        assert any(a < b and w < 0 for a, b, w in fine)
        assert any(a < b and w > 0 for a, b, w in fine)
        assert len({a for a, _, _ in fine}) < len(fine)
        # Coarse ticks coincide with a subset of the finer instants.
        _, coarse = checked(seed, 1200, 1000)
        ratio = 10**12
        assert coarse == tuple((-(a // -ratio), -(b // -ratio), w)
                               for a, b, w in fine)
    assert generate(5, 120, 1440) != generate(6, 120, 1440)


if __name__ == "__main__":
    main()
