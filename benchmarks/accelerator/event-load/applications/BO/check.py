"""Check display pump logs and direct power histograms."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(seed, n, horizon):
    job = generate(seed, n, horizon)
    assert type(job) is tuple and len(job) == 2
    size, events = job
    assert type(size) is int and size == horizon
    assert type(events) is tuple and len(events) == n
    assert job == generate(seed, n, horizon)
    for i, item in enumerate(events):
        assert type(item) is tuple and len(item) == 3
        start, stop, watts = item
        assert type(start) is type(stop) is type(watts) is int
        assert 0 <= start <= stop <= size
        assert 0 < abs(watts) <= 1_000_000
        role = i % 7
        if role == 0:
            on, off, main = item
            assert main > 0
        elif role == 1:
            assert on <= start <= stop <= off and -main < watts < 0
        elif role < 6:
            assert on <= start <= stop <= off and watts > 0
        else:
            assert start >= off and watts > 0
    if n >= 14:
        # The first two displays share the four show start times.
        for i in range(2, 6):
            assert events[i][0] == events[i + 7][0]
    return job


def check_ticks(horizon, events):
    counts = {}
    for tick in range(horizon):
        level = sum(w for start, stop, w in events if start <= tick < stop)
        assert level >= 0
        counts[level] = counts.get(level, 0) + 1
    expected = tuple(sorted(counts.items()))
    actual = direct(horizon, events)
    assert type(actual) is tuple and actual == expected
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair) and pair[1] > 0
    assert sum(t for _, t in actual) == horizon
    assert sum(w * t for w, t in actual) == sum((b - a) * w for a, b, w in events)
    assert direct(horizon, events[::-1]) == expected


def main():
    # The ten tick loads are 0, 200, 290, 210, 120, 290, 290, 200, 120, 120.
    events = ((1, 8, 200), (3, 5, -80), (2, 4, 90), (5, 7, 90),
              (8, 10, 120), (4, 4, 300))
    assert direct(10, events) == ((0, 1), (120, 3), (200, 2), (210, 1), (290, 3))
    check_ticks(10, events)

    cases = 0
    for seed in (0, 1, -342, 681, 2**73 + 9):
        for n in (0, 1, 2, 3, 6, 7, 8, 13, 14, 15, 27, 36, 56, 57, 85):
            for horizon in (0, 1, 2, 11, 25, 61, 101):
                check_ticks(*validate(seed, n, horizon))
                cases += 1
    assert cases >= 180

    # Huge time axes are generated and inspected only.
    for seed, n in ((0, 0), (1, 1), (-11, 14), (4382, 317)):
        _, large = validate(seed, n, 10**15)
        _, small = validate(seed, n, 49)
        assert tuple(e[2] for e in large) == tuple(e[2] for e in small)
        if large:
            assert large[0][0] > 2**32 and large[-1][1] < 10**15
    assert generate(1, 40, 86400) != generate(2, 40, 86400)
    print(f"Passed {cases} tiny cases, one hand calculation and large time checks")


if __name__ == "__main__":
    main()
