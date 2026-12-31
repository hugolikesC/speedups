"""Validate hourly rates against independent coverage checks."""

import importlib.util
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from specialist import solve


def read_workload(path):
    spec = importlib.util.spec_from_file_location("hire_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_hour(horizon, events):
    totals = Counter()
    for hour in range(horizon):
        totals[sum(w for a, b, w in events if a <= hour < b)] += 1
    return tuple(sorted(totals.items()))


def by_coverage(horizon, events):
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    boundaries = sorted(cuts)
    totals = Counter()
    for left, right in zip(boundaries, boundaries[1:]):
        total = sum(w for a, b, w in events if a <= left and right <= b)
        totals[total] += right - left
    return tuple(sorted(totals.items()))


def compare(h, events, expected):
    result = solve(h, events)
    assert type(result) is tuple
    for item in result:
        assert type(item) is tuple and len(item) == 2
        assert all(type(x) is int for x in item) and item[1] > 0
    assert result == expected, (h, events, result, expected)
    assert sum(d for _, d in result) == h
    assert sum(w*d for w, d in result) == sum((b-a)*w for a, b, w in events)


def main(workload):
    # The effective hires end at hours 7, 6 and 13, respectively.
    manual = ((0, 10, 450), (7, 10, -450), (2, 8, 120), (6, 8, -120), (5, 13, 155))
    answer = ((0, 11), (155, 6), (450, 2), (570, 3), (605, 1), (725, 1))
    compare(24, manual, answer)
    compare(24, tuple(reversed(manual)), answer)

    tiny = 0
    for h in (0, 1, 2, 3, 4, 7, 8, 10, 12, 17, 23, 24, 25, 47, 49, 96, 120, 144, 168, 169, 336):
        for n in (0, 1, 2, 3, 4, 5, 7, 10, 12, 15, 23, 39, 61, 90):
            horizon, events = workload.generate(tiny * 7 - 303, n, h)
            assert horizon == h and len(events) == n
            expected = by_hour(h, events)
            assert expected == workload.direct(h, events)
            compare(h, events, expected)
            tiny += 1

    credits = 0
    for seed, size, h in ((7, 49, 10**15), (821, 57, 10**15-1),
                          (15, 128, 10**14+17), (-49, 105, 10**12+99)):
        horizon, events = workload.generate(seed, size, h)
        for i, (a, b, w) in enumerate(events):
            if w < 0:
                start, end, rate = events[i-1]
                assert i and start < a < b == end and rate == -w and b-a <= 3
                credits += 1
        expected = by_coverage(horizon, events)
        compare(horizon, events, expected)
        compare(horizon, tuple(reversed(events)), expected)
    assert credits > 0

    # Unmatched credits, coincident changes and full offsets also work.
    h = 10**15
    compare(h, ((2, h, 360), (2, h, -360)), ((0, h),))
    extras = ((0, 7, -2), (1, 7, 2), (7, 10, -1), (7, 7, 300), (8, 10, -1))
    for h in (10, 11, 10**15):
        compare(h, extras, by_coverage(h, extras))
    print(tiny, "short ledgers and four huge sparse ledgers passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("pass the designated workload.py path")
    main(read_workload(sys.argv[1]))
