"""Validate the meter specialist against ticks and interval membership."""

from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("meter_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def count_spans(events, bounds):
    # Recompute the active set on every requested span. No knowledge
    # of the schedule, grid, or relative order of records is needed.
    totals = {}
    for left, right in zip(bounds, bounds[1:]):
        level = sum(w for a, b, w in events if a <= left < b)
        totals[level] = totals.get(level, 0) + (right - left)
    return tuple(sorted(totals.items()))


def verify(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert actual == expected, (horizon, len(events), actual[:5], expected[:5])
    assert sum(t for _, t in actual) == horizon
    assert sum(w * t for w, t in actual) == sum((b - a) * w for a, b, w in events)


def sparse(horizon, events):
    bounds = {0, horizon}
    for a, b, _ in events:
        bounds.update((a, b))
    verify(horizon, events, count_spans(events, sorted(bounds)))


def hand_checks():
    records = ((20, 57, 3000), (19, 69, 100), (24, 55, 2300), (44, 55, 1500))
    # The four nested widths from outside to inside are 50, 37, 31 and 11.
    verify(96, records[:1], ((0, 59), (3000, 37)))
    verify(96, records[:2], ((0, 46), (100, 13), (3100, 37)))
    verify(96, records[:3], ((0, 46), (100, 13), (3100, 6), (5400, 31)))
    verify(96, records, ((0, 46), (100, 13), (3100, 6), (5400, 20), (6900, 11)))

    # Physical readings are positive. Add synthetic reversing entries
    # on the same grid to challenge the multi-firing arithmetic.
    for horizon in (96, 96 * 2**40, 10**15):
        original = tuple(((a * horizon + 48) // 96, (b * horizon + 48) // 96, w)
                         for a, b, w in records)
        reverse = tuple((a, b, -w) for a, b, w in original)
        verify(horizon, original + reverse, ((0, horizon),))
        sparse(horizon, reverse + original[1:])


def check(app):
    hand_checks()
    tiny = 0
    large = 0
    for seed in (-35, 0, 17):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 13, 23, 24, 25, 26, 27, 28, 49, 73):
            for h in (0, 1, 2, 7, 23, 24, 47, 48, 95, 96, 97, 193):
                horizon, events = app.generate(seed, n, h)
                assert horizon == h and len(events) == n
                expected = count_spans(events, range(h + 1))
                verify(horizon, events, expected)
                assert app.direct(horizon, events) == expected
                tiny += 1
    for n in (1, 3, 5, 11, 23, 24, 25, 27, 49, 98, 144):
        grid = 96 * ((n + 23) // 24)
        exact = grid * 2**40
        # Exercise the change in bucket width on both sides of a
        # power of two, exact quarter widths, and half-up rounding.
        for h in (exact - 1, exact, exact + 1, exact + grid // 2, 10**15 - 1, 10**15):
            assert h <= 10**15
            sparse(*app.generate(71 + n, n, h))
            large += 1
    # Keep one six-kiln day fixed. With this spacing the number of
    # buckets approaches twice the number of quarters.
    for remainder in range(96):
        horizon = 96 * (2**39 - 1) + remainder
        sparse(*app.generate(713, 24, horizon))
        large += 1
    print(tiny, "tiny and", large, "large generated schedules passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply the designated workload.py")
    check(load_application(sys.argv[1]))
