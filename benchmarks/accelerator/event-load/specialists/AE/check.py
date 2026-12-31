"""Check loan durations against direct counts and independent gap counts."""

import importlib.util
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import _minute_grid, solve


def application(path):
    spec = importlib.util.spec_from_file_location("loan_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple and result == expected
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert sum(d for _, d in result) == horizon
    assert sum(v*d for v, d in result) == sum((b-a)*w for a, b, w in events)


def gap_count(horizon, events):
    # Count active records afresh in each nonempty gap, without a running sum.
    points = [0, horizon]
    for a, b, _ in events:
        points.extend((a, b))
    points.sort()
    out = Counter()
    for a, b in zip(points, points[1:]):
        if a < b:
            out[sum(w for start, end, w in events if start <= a < end)] += b-a
    return tuple(sorted(out.items()))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Provide the assigned workload.py as the only argument")
    loans = application(sys.argv[1])
    tiny = 0
    for seed in (-13, 0, 5, 27, 112, 903):
        for n in (0, 1, 2, 7, 17, 42, 80):
            for h in (0, 1, 3, 6, 15, 37, 98, 151):
                horizon, events = loans.generate(seed, n, h)
                assert horizon == h and len(events) == n
                counts = Counter(sum(w for a, b, w in events if a <= tick < b)
                                 for tick in range(h))
                expected = tuple(sorted(counts.items()))
                check(h, events, expected)
                assert loans.direct(h, events) == expected
                tiny += 1
    assert tiny >= 200
    check(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    check(7, ((0, 3, 2), (3, 7, 2), (0, 7, -2), (3, 3, 28)), ((0, 7),))

    minutes = 40 * 7 * 1440
    for i, h in enumerate((10**15, 10**15-1, minutes * (2**31-1), 2**49+19)):
        horizon, events = loans.generate(403+i, 191+37*i, h)
        assert horizon == h
        expected = gap_count(h, events)
        check(h, events, expected)
        check(h, events[::-1], expected)
        # Also exercise the narrow-hash path on wide Python builds.
        assert _minute_grid(h, events) == expected
        refunds = tuple((a, b, -w) for a, b, w in events)
        check(h, events + refunds, ((0, h),))
        assert _minute_grid(h, events + refunds) == ((0, h),)

    # Replicate a small export to cross the array cutoff and check maximum
    # event count. Multiplicity scales the levels, leaving durations intact.
    for h, copies in ((35100, 450), (35101, 450), (10**15, 5000)):
        _, events = loans.generate(56, 40, h)
        expected = tuple((v*copies, d) for v, d in gap_count(h, events))
        check(h, events * copies, expected)
    print(tiny, "tiny trials, four large grids, cancellation, cutoff and maximum count verified")


if __name__ == "__main__":
    main()
