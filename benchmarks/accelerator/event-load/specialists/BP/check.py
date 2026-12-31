"""Compare the staging specialist with independent occupancy counts."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def read_application(filename):
    spec = spec_from_file_location("scan_application", filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(horizon, events):
    assert horizon <= 256
    counts = Counter()
    for t in range(horizon):
        counts[sum(w for a, b, w in events if a <= t < b)] += 1
    return tuple(sorted(counts.items()))


def by_span(horizon, events):
    # Independently count contributors at each span's final tick.
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    times = sorted(boundaries)
    counts = Counter()
    for start, stop in zip(times, times[1:]):
        counts[sum(w for a, b, w in events if a <= stop - 1 < b)] += stop - start
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert result == expected
    assert solve(horizon, events[::-1]) == expected
    assert sum(t for _, t in result) == horizon
    assert sum(w * t for w, t in result) == sum((b - a) * w for a, b, w in events)


def check(application):
    trials = 0
    for seed in (-13, 0, 7, 21, 575):
        for n in (0, 1, 3, 8, 15, 16, 32, 59):
            for h in (0, 1, 2, 7, 31, 64, 119, 256):
                data = application.generate(seed, n, h)
                expected = literal(*data)
                assert application.direct(*data) == expected
                verify(*data, expected)
                trials += 1
    assert trials == 320

    week = 7 * 1440
    for horizon in (1439, 1440, 1441, week - 1, week, week + 1, 2 * week + 803):
        data = application.generate(47, 81, horizon)
        verify(*data, by_span(*data))

    for seed, horizon, count in (
        (2, 10**15, 160),
        (61, 10**15 - 1, 27),
        (86, 2**48 + 373, 101),
        (117, 10**12 + 241, 49),
    ):
        data = application.generate(seed, count, horizon)
        expected = by_span(*data)
        verify(*data, expected)
        # Two cancelling reservations longer than any normal transfer
        # exercise the general path after the weekly tables have been built.
        extended = data[1] + ((0, horizon, 7), (0, horizon, -7))
        verify(horizon, extended, expected)

    # Five independent week boundaries. Each contributes two minutes at 15,
    # three cancelled minutes and three minutes at -4.
    h = 10**15
    signed = tuple(
        event
        for boundary in (9 * week, 2 * week, 7 * week, 3 * week, 5 * week)
        for event in (
            (boundary - 3, boundary + 5, 10),
            (boundary - 1, boundary + 2, -10),
            (boundary + 2, boundary + 5, -14),
            (boundary - 3, boundary - 1, 5),
        )
    )
    verify(h, signed, ((-4, 15), (0, h - 25), (15, 10)))
    verify(8, ((0, 4, -1), (4, 8, -2), (4, 4, 5), (0, 8, 0)), ((-2, 4), (-1, 4)))
    verify(h, ((1, h, -2),), ((-2, h - 1), (0, 1)))
    verify(h, ((0, h, 0),), ((0, h),))
    verify(h, ((h, h, 91),), ((0, h),))

    # No idle time when the last release of one table exactly coincides
    # with the next table's first reservation.
    chain = tuple((i * week, (i + 1) * week, 9) for i in range(20))
    verify(20 * week, chain, ((9, 20 * week),))
    overlaps = tuple((i * week, (i + 2) * week, 1) for i in range(19))
    verify(20 * week, overlaps, ((1, 2 * week), (2, 18 * week)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the designated workload.py as the only argument")
    check(read_application(sys.argv[1]))
