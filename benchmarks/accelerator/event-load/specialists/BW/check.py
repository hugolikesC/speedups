"""Cross-check the timetable specialist on small and sparse time grids."""

from bisect import bisect_right
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(filename):
    spec = spec_from_file_location("booking_application", filename)
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    return application


def per_tick(horizon, events):
    assert horizon <= 128
    levels = Counter(sum(w for a, b, w in events if a <= t < b)
                     for t in range(horizon))
    return tuple(sorted(levels.items()))


def prefix(records):
    ordered = sorted(records)
    times = [time for time, _ in ordered]
    totals = list(accumulate((weight for _, weight in ordered), initial=0))
    return times, totals


def separate_totals(horizon, events):
    # Answer each span independently by searching two cumulative series.
    # This does not use a timetable grid or update a running seat count.
    starts, boarded = prefix((a, w) for a, _, w in events)
    stops, left = prefix((b, w) for _, b, w in events)
    cuts = sorted({0, horizon}.union(starts, stops))
    histogram = Counter()
    for t, end in zip(cuts, cuts[1:]):
        level = boarded[bisect_right(starts, t)] - left[bisect_right(stops, t)]
        histogram[level] += end - t
    return tuple(sorted(histogram.items()))


def verify(horizon, events, expected):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    previous = -1
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        level, width = pair
        assert type(level) is type(width) is int
        assert level > previous and width > 0
        previous = level
    assert sum(width for _, width in answer) == horizon
    assert sum(level * width for level, width in answer) == sum(
        (b - a) * w for a, b, w in events
    )
    assert answer == expected, (horizon, len(events), answer[:10], expected[:10])


def main(filename):
    app = load_application(filename)
    # Partial and complete cancellations, a touching trip and a collapsed ride.
    manual = ((0, 2, 3), (0, 2, -1), (2, 5, 1), (2, 5, -1), (4, 7, 2), (7, 7, 1))
    verify(8, manual, ((0, 3), (2, 5)))
    count = 0
    cancellation = False
    for seed in (0, 1, -183, 769, 2**40 + 7):
        for n in (0, 1, 2, 4, 7, 8, 11, 17, 23, 31, 49):
            for h in (0, 1, 2, 7, 16, 17, 48, 83, 127):
                horizon, events = app.generate(seed, n, h)
                expected = per_tick(horizon, events)
                assert app.direct(horizon, events) == expected
                verify(horizon, events, expected)
                cancellation |= any(w < 0 and a < b for a, b, w in events)
                count += 1
    assert count >= 200 and cancellation

    huge = (
        (12, 3, 10**15),
        (62, 14, 10**15 - 1),
        (98, 33, (1 << 49) + 7),
        (-71, 67, 57_600 << 34),
        # Exercise the shifted index, including nonuniform rounded gaps.
        (142, 7_300, 10**15),
    )
    for seed, n, h in huge:
        horizon, events = app.generate(seed, n, h)
        expected = separate_totals(horizon, events)
        verify(horizon, events, expected)
        verify(horizon, events[::-1], expected)

    # At two ticks per second the index needs 57,601 slots. Adding the
    # last record moves this log across the eight-slots-per-record limit.
    horizon, events = app.generate(173, 7_201, 115_200)
    for prefix_log in (events[:-1], events):
        verify(horizon, prefix_log, separate_totals(horizon, prefix_log))
    print(f"Passed {count} tiny cases, a hand check, {len(huge)} large cases in both orders"
          " and two index boundary cases")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected one workload file")
    main(sys.argv[1])
