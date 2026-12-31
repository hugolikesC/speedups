"""Compare rental forecasts with independent daily and span controls."""

import sys
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from specialist import solve
finally:
    sys.path.pop(0)


def load_workload(filename):
    spec = spec_from_file_location("rental_workload", filename)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_day(horizon, events):
    counts = Counter(
        sum(panels for a, b, panels in events if a <= day < b)
        for day in range(horizon)
    )
    return tuple(sorted(counts.items()))


def by_span(horizon, events):
    # Few records on a long calendar. Test every booking independently
    # for each span, carrying no changes or levels between boundaries.
    cuts = sorted({0, horizon} | {day for a, b, _ in events for day in (a, b)})
    counts = Counter()
    for left, right in zip(cuts, cuts[1:]):
        level = sum(p for a, b, p in events if a <= left and right <= b)
        counts[level] += right - left
    return tuple(sorted(counts.items()))


def check(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 for pair in result)
    assert all(type(p) is int and type(d) is int and d > 0 for p, d in result)
    assert sum(d for _, d in result) == horizon
    assert sum(p * d for p, d in result) == sum((b - a) * w for a, b, w in events)
    assert result == expected, (horizon, len(events), result, expected)


def generated(workload):
    for seed in (0, 1, -19, 4387):
        for n in (0, 1, 2, 3, 7, 14, 32, 71):
            for horizon in (0, 1, 4, 5, 7, 8, 16, 31, 84, 129):
                h, events = workload.generate(seed, n, horizon)
                assert h == horizon and len(events) == n
                expected = by_day(h, events)
                assert workload.direct(h, events) == expected
                check(h, events, expected)

    saw_collection = False
    saw_weekend = False
    for seed, n, horizon in (
        (778, 3, 10**12 + 17),
        (-83, 23, 10**13 + 21),
        (19, 64, 10**14 + 93),
        (42, 181, 10**15 - 1),
        (91, 240, 10**15),
    ):
        h, events = workload.generate(seed, n, horizon)
        assert h == horizon and len(events) == n
        saw_collection |= any(p < 0 for _, _, p in events)
        saw_weekend |= any(a % 7 == 5 for a, _, _ in events)
        expected = by_span(h, events)
        check(h, events, expected)
        check(h, events[::-1], expected)
    assert saw_collection and saw_weekend


def handovers():
    h = 10**15
    # Twelve weeks with a partial return followed by a separate festival.
    hire = ((126, 210, 80), (133, 210, -40))
    festival = ((283, 288, 20), (285, 287, 4))
    check(h, hire + festival, ((0, h - 89), (20, 3), (24, 2), (40, 77), (80, 7)))

    # A third booking intersects only the second block of the first hire.
    extra = ((154, 157, 6),)
    for events in (hire + festival + extra, extra + hire + festival):
        check(h, events, by_span(h, events))
    check(h, ((126, 128, 7), (128, 131, 8)), ((0, h - 5), (7, 2), (8, 3)))
    # The new booking exactly replaces the panels collected on day seven.
    check(28, ((0, 28, 64), (7, 28, -32), (7, 28, 32)), ((64, 28),))
    check(14, ((0, 7, 8), (7, 14, 8)), ((8, 14),))
    check(h, ((7, 7, 50),), ((0, h),))

    # Two equal waves of repair hires. Exercise both sides of the indexed
    # calendar cutoff, including a net zero change at the handover.
    waves = ((0, 7, 20),) * 2048 + ((7, 14, 20),) * 2048
    for horizon in (4095, 4096, 4097):
        check(horizon, waves, ((0, horizon - 14), (40960, 14)))
    check(4096, waves[:-1], ((0, 4082), (40940, 7), (40960, 7)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply workload.py as the only argument")
    generated(load_workload(sys.argv[1]))
    handovers()
    print("ok")
