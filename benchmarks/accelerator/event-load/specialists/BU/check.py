"""Compare the specialist with dense and independent boundary controls."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("bin_ledger_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def independent(horizon, events):
    # Recount active records from scratch on each constant stretch.
    boundaries = {0, horizon}
    for start, end, _ in events:
        boundaries.update((start, end))
    points = sorted(boundaries)
    lengths = {}
    for left, right in zip(points, points[1:]):
        bins = sum(w for a, b, w in events if a <= left < b)
        lengths[bins] = lengths.get(bins, 0) + right - left
    return tuple(sorted(lengths.items()))


def compare(horizon, events, expected=None):
    reference = independent(horizon, events)
    if expected is not None:
        assert reference == expected
    answer = solve(horizon, events)
    assert type(answer) is tuple
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int and row[1] > 0
    assert answer == reference, (horizon, len(events), answer, reference)
    assert solve(horizon, events[::-1]) == answer
    assert sum(width for _, width in answer) == horizon
    assert sum(k * width for k, width in answer) == sum((b - a) * v for a, b, v in events)


def crossovers():
    # A cancelled deposit cannot create an intermediate level. The first
    # possible early collection is in slot 48 and needs a longer horizon.
    openings = ((23, 48, 4), (0, 48, 9), (2, 48, 2), (23, 48, -4))
    compare(48, openings, ((9, 2), (11, 46)))
    compare(49, ((0, 49, 9), (48, 49, -2)), ((7, 1), (9, 48)))
    # Short schedules outside the generator can also use the common sweep.
    compare(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    compare(43, ((0, 43, 4), (10, 43, -7)), ((-3, 33), (4, 10)))
    compare(41, ((30, 41, 8),), ((0, 30), (8, 11)))

    width = 28 * 96
    for boundary in (width, 2 * width, (10**15 // width - 1) * width):
        start, end = boundary - 92, boundary + 66
        booking = (start, end, 6)
        cancellation = (start, end, -6)
        horizon = boundary + 120
        compare(horizon, (booking, cancellation), ((0, horizon),))
        # Six bins cross the boundary. Another three arrive eight slots
        # later. Two of the original six are collected six slots early.
        events = (
            (boundary + 8, end, 3),
            booking,
            (boundary + 60, end, -2),
            (boundary - 90, boundary - 34, 4),
            (boundary - 90, boundary - 34, -4),
        )
        compare(horizon, events, ((0, horizon - 158), (6, 100), (7, 6), (9, 52)))
        # A deferred pickup clipped precisely to a block edge.
        compare(boundary, ((start, boundary, 6),), ((0, start), (6, 92)))

    # Exercise the global fallback on a deliberately longer signed interval.
    h = 10**15
    compare(h, ((1, h - 2, 4), (3, h - 8, -7), (h, h, 100)))
    compare(h, ((0, h, 4), (0, h, -4)), ((0, h),))
    compare(h, ((0, h, 2),), ((2, h),))


def main(workload):
    small = (0, 1, 13, 24, 47, 48, 49, 56, 66, 74, 96, 97, 147, 170, 201)
    for seed in (-17, 0, 5, 19, 37):
        for n in (0, 1, 3, 9, 18, 39):
            for h in small:
                args = workload.generate(seed, n, h)
                compare(*args, workload.direct(*args))

    for h in (2687, 2688, 2689, 2750, 5376, 10001):
        compare(*workload.generate(92, 80, h))

    for seed, h in enumerate((10**15, 10**15 - 1, 2**49 + 19, 10**14 + 63)):
        compare(*workload.generate(seed, 113, h))
    crossovers()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Give the designated workload.py as the only argument.")
    main(load_workload(sys.argv[1]))
