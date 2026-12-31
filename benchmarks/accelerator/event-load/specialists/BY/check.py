"""Independent sample and interval checks for the orchard specialist."""

from bisect import bisect_right
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("orchard", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(horizon, events):
    assert horizon <= 500
    counts = Counter()
    for t in range(horizon):
        flow = sum(w for a, b, w in events if a <= t < b)
        counts[flow] += 1
    return tuple(sorted(counts.items()))


def prefixes(events, field):
    times = []
    amounts = [0]
    for event in sorted(events, key=lambda record: record[field]):
        times.append(event[field])
        amounts.append(amounts[-1] + event[2])
    return times, amounts


def by_search(horizon, events):
    # Each boundary independently queries all starts and all stops to
    # date. No assumptions about the controller grid or record pairing.
    opened, on = prefixes(events, 0)
    closed, off = prefixes(events, 1)
    edges = sorted({0, horizon, *opened, *closed})
    counts = Counter()
    for a, b in zip(edges, edges[1:]):
        rate = on[bisect_right(opened, a)] - off[bisect_right(closed, a)]
        counts[rate] += b - a
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert all(a[0] < b[0] for a, b in zip(answer, answer[1:]))
    assert sum(d for _, d in answer) == horizon
    assert sum(v * d for v, d in answer) == sum((b - a) * w for a, b, w in events)
    assert answer == expected, (horizon, events[:6], answer[:8], expected[:8])


def small_tests(app):
    horizons = (0, 1, 2, 3, 7, 11, 31, 59, 60, 77, 89, 120, 156, 191, 245, 327, 431)
    sizes = (0, 1, 2, 3, 4, 5, 6, 8, 11, 15, 18, 23, 33, 47, 68, 89, 113, 128)
    trials = 0
    for seed in (None, -903, -2, -1, 0, 1, 2, 3, 5, 7, 13, 49, 101, 761, 2**64 + 17):
        for n in sizes:
            h = horizons[trials % len(horizons)]
            data = app.generate(seed, n, h)
            expected = literal(*data)
            assert expected == app.direct(*data)
            assert expected == by_search(*data)
            verify(*data, expected)
            trials += 1
    assert trials >= 200

    for n in (7, 19, 51, 97):
        for h in (4 * n - 1, 4 * n, 4 * n + 1):
            data = app.generate(72, n, h)
            verify(*data, literal(*data))
    # An early closure at 13 cancels the scheduled change at 16.
    verify(20, ((1, 10, 40), (10, 16, 50), (13, 16, -50)), ((0, 8), (40, 9), (50, 3)))
    verify(100, ((19, 42, 48), (19, 42, -48)), ((0, 100),))


def long_tests(app):
    scale = 1 << 34
    grid = 43200 * scale
    horizons = (10**15, 10**15 - 1, grid - 1, grid, grid + 1, 831012987654321)
    for seed, h in enumerate(horizons):
        _, events = app.generate(seed, 183, h)
        assert any(w < 0 and a < b for a, b, w in events)
        expected = by_search(h, events)
        verify(h, events, expected)
        verify(h, events[::-1], expected)

    # Here all grid slots are enabled. The horizon is not an integer
    # multiple of the controller period, so rounding must be preserved.
    data = app.generate(-71, 10800, grid + 17239)
    verify(*data, by_search(*data))

    # Repeating an entire log scales all flow levels, preserving the
    # duration at each one. Test both sides of the first two-tick slot.
    for h in (86399, 86400, 86401):
        _, log = app.generate(49, 144, h)
        counts = by_search(h, log)
        verify(h, log * 150, tuple((v * 150, d) for v, d in counts))

    # Reuse references to cover both upper bounds with a small oracle.
    h, log = app.generate(63, 200, 10**15)
    counts = by_search(h, log)
    verify(h, log * 1000, tuple((v * 1000, d) for v, d in counts))

    # A pair of off-grid boundaries in the same slot must fall back to
    # the sparse representation, whether a start or a stop arrives last.
    pad = ((0, 0, 1),) * 10800
    verify(grid, ((1, 6, 24),) + pad, ((0, grid - 5), (24, 5)))
    rows = ((0, scale, 50), (1, 2 * scale, 30)) + pad
    verify(grid, rows, ((0, grid - 2 * scale), (30, scale), (50, 1), (80, scale - 1)))


if __name__ == "__main__":
    application = load_application(sys.argv[1])
    small_tests(application)
    long_tests(application)
