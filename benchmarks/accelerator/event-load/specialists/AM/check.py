"""Compare studio billing against independently reconstructed active sets."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("booth_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def active_sets(horizon, events):
    # Recalculate each span directly, ignoring both the day layout and
    # the order in which the original fees and adjustments were posted.
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    times = sorted(boundaries)
    durations = {}
    for t, stop in zip(times, times[1:]):
        level = sum(rate for a, b, rate in events if a <= t < b)
        durations[level] = durations.get(level, 0) + (stop - t)
    return tuple(sorted(durations.items()))


def verify(horizon, events):
    for a, b, _ in events:
        assert a == b or a // 720 == (b - 1) // 720
    expected = active_sets(horizon, events)
    for rows in (events, events[::-1]):
        actual = solve(horizon, rows)
        assert type(actual) is tuple
        for pair in actual:
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
        assert actual == expected, (horizon, rows[:5], actual, expected)
        assert sum(d for _, d in actual) == horizon
        assert sum(k * d for k, d in actual) == sum((b - a) * w for a, b, w in rows)
    return expected


def examples():
    # A cancellation runs right up to closing. On the following day a
    # guest joins a 45-minute booking after its first ten minutes.
    rows = ((705, 720, 3), (705, 720, -3), (720, 765, 5), (730, 765, 2))
    assert verify(1440, rows) == ((0, 1395), (5, 10), (7, 35))
    # A failed take reverses the fee and adds one more credit per minute.
    assert verify(720, ((60, 90, 3), (62, 68, -4))) == ((-1, 6), (0, 690), (3, 24))
    verify(720, ((15, 60, 3), (45, 105, 5)))
    verify(720, ((15, 60, 3), (60, 90, 3)))


def main(path):
    application = load_workload(path)
    examples()
    count = 0
    for seed in (-41, 0, 3, 17, 211):
        for n in (0, 1, 2, 3, 7, 15, 34):
            for horizon in (0, 1, 9, 15, 48, 253, 719, 720, 721, 1451):
                batch = application.generate(seed, n, horizon)
                expected = verify(*batch)
                assert application.direct(*batch) == expected
                count += 1

    for n in (179, 180, 181):
        batch = application.generate(25, n, 720)
        assert verify(*batch) == application.direct(*batch)

    # The same postings fit both representations. Include a discount,
    # a lone booking and two independent bookings in one day.
    rows = (
        (15, 60, 3), (15, 60, -1), (725, 733, 2),
        (1440, 1485, 5), (1500, 1515, 3),
    )
    for horizon in (3599, 3600, 3601):
        expected = ((0, horizon - 113), (2, 53), (3, 15), (5, 45))
        assert verify(horizon, rows) == expected

    # No dense control on long windows.
    for seed, horizon in enumerate((10**15, 10**15 - 1, 2**49 + 37, 2**39 + 719)):
        verify(*application.generate(seed, 97, horizon))
    h = 10**15
    assert verify(h, ()) == ((0, h),)
    day = (h // 720 - 1) * 720
    _, rows = application.generate(86, 201, 720)
    verify(h, tuple((day + a, day + b, rate) for a, b, rate in rows))
    assert verify(h, ((day, day + 15, 3), (day, day + 15, -3))) == ((0, h),)
    # Exercise both a full closing and a truncated final day near the
    # largest endpoint, keeping their simultaneous changes separate.
    boundary = day + 720
    _, tail = application.generate(121, 182, h - boundary)
    end_rows = tuple((boundary + a, boundary + b, rate) for a, b, rate in tail)
    verify(h, ((boundary - 15, boundary, 3),) + end_rows + ((h - 5, h, 2),))
    print("Passed", count, "tiny cases, day boundaries, dense and sparse checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("provide one workload.py argument")
    main(sys.argv[1])
