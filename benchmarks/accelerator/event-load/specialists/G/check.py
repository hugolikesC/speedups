"""Exercise cue nesting, shared boundaries and concurrent stages."""

import importlib.util
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def read_workload(path):
    spec = importlib.util.spec_from_file_location("lighting_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(horizon, events):
    totals = Counter()
    for minute in range(horizon):
        totals[sum(w for a, b, w in events if a <= minute < b)] += 1
    return tuple(sorted(totals.items()))


def sparse_reference(horizon, events):
    # Recompute from all cues on each distinct segment without a delta scan.
    boundaries = {0, horizon}
    for a, b, _ in events:
        boundaries.update((a, b))
    ordered = sorted(boundaries)
    totals = Counter()
    for left, right in zip(ordered, ordered[1:]):
        power = sum(w for a, b, w in events if a <= left and right <= b)
        totals[power] += right - left
    return tuple(sorted(totals.items()))


def verify(horizon, events, expected):
    copy = tuple((a, b, w) for a, b, w in events)
    result = solve(horizon, events)
    assert type(result) is tuple and result == expected, (horizon, len(events), result, expected)
    assert copy == events
    assert all(type(pair) is tuple and len(pair) == 2 for pair in result)
    assert all(type(p) is int and type(d) is int and d > 0 for p, d in result)
    assert sum(d for _, d in result) == horizon
    assert sum(p * d for p, d in result) == sum((b - a) * w for a, b, w in events)


def test_small(app):
    trials = 0
    for n in (0, 1, 2, 3, 4, 5, 8, 11, 12, 16, 27, 28, 36, 47, 48, 73, 115, 165):
        cutoff = 30 * ((n + 4) // 16)
        for h in (0, 1, 2, 8, 17, 29, 30, 31, 59, 60, 61, 97, 130,
                  max(0, cutoff - 1), cutoff, cutoff + 1):
            horizon, events = app.generate(41 * trials + 11, n, h)
            expected = literal(horizon, events)
            verify(horizon, events, expected)
            assert app.direct(horizon, events) == expected
            trials += 1
    assert trials == 288


def test_long(app):
    for seed, n, h in (
        (31, 4, 10**12 + 77),
        (99, 17, 2**45),
        (82, 49, 10**14 - 1),
        (23, 85, 2**49 + 1),
        (102, 184, 10**15 - 1),
        (710, 301, 10**15),
    ):
        horizon, events = app.generate(seed, n, h)
        expected = sparse_reference(horizon, events)
        verify(horizon, events, expected)
        verify(horizon, events[::-1], expected)


def test_cancellation():
    h = 10**15
    base = ((1, h - 1, 60), (4, h - 4, 300), (6, h - 4, 90))
    cancel = ((20, 100, -90), (20, 100, 90))
    expected = ((0, 2), (60, 6), (360, 2), (450, h - 10))
    verify(h, base + cancel, expected)
    verify(h, base + cancel + ((30, 60, 12), (30, 60, -12)), expected)
    effects = ((20, 100, -60), (50, 100, 25), (20, 76, 40), (36, 91, 12),
               (100, 200, 100), (120, 180, 25))
    verify(h, base + effects, sparse_reference(h, base + effects))
    verify(h, ((3, h, -6), (0, h, 6)), ((0, h - 3), (6, 3)))


def test_parallel_cutoff(app):
    # At most 36 cues precede each subsequent setup and only the last
    # can have up to 47. These 5200 cues cannot fit 136 separate slots.
    h, events = app.generate(163, 5200, 4096)
    expected = app.direct(h, events)
    verify(h, events, expected)
    # Keeping the same cues and appending an idle minute changes the
    # endpoint storage strategy without changing any occupied durations.
    extended = dict(expected)
    extended[0] = extended.get(0, 0) + 1
    verify(h + 1, events, tuple(sorted(extended.items())))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the assigned workload.py as the sole argument")
    workload = read_workload(sys.argv[1])
    test_small(workload)
    test_long(workload)
    test_cancellation()
    test_parallel_cutoff(workload)
