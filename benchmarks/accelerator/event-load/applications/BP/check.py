"""Check staging jobs and compare short reports with an independent oracle."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def inputs(seed, n, horizon):
    result = generate(seed, n, horizon)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, horizon)
    h, events = result
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(item) is int for item in event)
        start, stop, size = event
        assert 0 <= start <= stop <= horizon
        assert 0 < size <= 1000000
        if horizon:
            assert start < stop
        if horizon >= 1440:
            assert 480 < start % 1440 <= 960
            assert stop == horizon or stop % 30 == 0
    return events


def compare(horizon, events):
    assert horizon <= 2880
    observed = {}
    for minute in range(horizon):
        space = sum(mib for start, stop, mib in events if start <= minute < stop)
        observed[space] = observed.get(space, 0) + 1
    report = direct(horizon, events)
    assert type(report) is tuple and report == tuple(sorted(observed.items()))
    for pair in report:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(item) is int for item in pair)
        assert pair[1] > 0
    assert sum(length for _, length in report) == horizon
    assert sum(mib * length for mib, length in report) == sum(
        (stop - start) * mib for start, stop, mib in events)
    return report


def check():
    # Two folders leave at minute six just as a third arrives. A fourth
    # stays across that change. Minute zero and minute nine are idle.
    jobs = ((1, 6, 50), (3, 6, 120), (6, 9, 70), (4, 9, 20))
    report = compare(10, jobs)
    assert report == ((0, 2), (50, 2), (90, 3), (170, 1), (190, 2))
    assert sum(mib * length for mib, length in report) == 920

    # The dense control also supports signed loads and empty intervals.
    signed = ((1, 4, 10), (1, 4, -10), (0, 2, -3), (4, 6, 7), (1, 1, 99))
    assert compare(6, signed) == ((-3, 2), (0, 2), (7, 2))
    assert compare(4, ((0, 4, 9), (0, 4, 9))) == ((18, 4),)

    trials = 0
    for seed in (-95, 0, 1, 77, 919, 2**60 + 5):
        for n in (0, 1, 2, 7, 16, 37, 89):
            for h in (0, 1, 2, 5, 17, 43, 101):
                events = inputs(seed, n, h)
                compare(h, events)
                trials += 1
    for h in (1439, 1440, 1441, 2880):
        compare(h, inputs(347, 42, h))

    # No dense allocation for long observations.
    h = 10**15
    inputs(14, 0, h)
    inputs(31, 1, h)
    archive = inputs(38, 2048, h)
    assert archive != inputs(39, 2048, h)
    assert len({end for _, end, _ in archive}) < len(archive)
    assert len({size for _, _, size in archive}) > 40
    assert len({start // 1440 for start, _, _ in archive}) > 1
    assert any(start // 1440 < end // 1440 for start, end, _ in archive)
    print(trials, "tiny comparisons passed with hand, day-boundary and large-time checks")


if __name__ == "__main__":
    check()
