"""Check the maintenance specialist against literal visits and exact orbit sums."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("maintenance_workload", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def orbit(nxt, cost, start):
    # Discover the actual tail independently of the seven-visit bound.
    positions = {}
    route = []
    charges = []
    x = start
    while x not in positions:
        positions[x] = len(route)
        route.append(x)
        charges.append(cost[x])
        x = nxt[x]
    return route, charges, positions[x]


def reference(nxt, cost, queries):
    results = []
    for start, steps in queries:
        route, charges, entry = orbit(nxt, cost, start)
        if steps < entry:
            results.append((route[steps], sum(charges[:steps])))
            continue
        turns, tail = divmod(steps - entry, len(route) - entry)
        balance = sum(charges[:entry]) + turns * sum(charges[entry:])
        balance += sum(charges[entry:entry + tail])
        results.append((route[entry + tail], balance))
    return tuple(results)


def verify(data, expected):
    got = solve(*data)
    assert type(got) is tuple and len(got) == len(data[2])
    for query, item, want in zip(data[2], got, expected):
        assert type(item) is tuple and len(item) == 2
        assert type(item[0]) is type(item[1]) is int
        assert item == want, (query, item, want)
    assert got == expected


def small_trials(app):
    for seed in (-23, 0, 7, 496):
        for n in (1, 2, 7, 31, 56, 147):
            for horizon in (0, 1, 2, 6, 7, 8, 11, 31, 97, 143):
                m = 1 + (seed + n + horizon) % 29
                data = app.generate(seed, n, m, horizon)
                expected = app.direct(*data)
                verify(data, expected)
                assert reference(*data) == expected
    for m in (0, 1, 2, 3, 4):
        for horizon in (127, 128, 129, 361):
            data = app.generate(401, 199, m, horizon)
            verify(data, app.direct(*data))


def long_trials(app):
    huge = 10**15
    for n, m in ((1, 7), (3, 91), (406, 44), (1973, 7), (2400, 50), (2401, 50)):
        for seed in (8, -109):
            data = app.generate(seed, n, m, huge)
            verify(data, reference(*data))

    # Probe every catch-up depth and repeat the same requests on both
    # sides of the sparse lookup boundary. No long walk is simulated.
    nxt, cost, _ = app.generate(1291, 3107, 0, huge)
    starts = {}
    for start in range(len(nxt)):
        route, _, depth = orbit(nxt, cost, start)
        assert 0 <= depth <= 7 and 1 <= len(route) - depth <= 203
        starts.setdefault(depth, start)
        if len(starts) == 8:
            break
    assert set(starts) == set(range(8))
    requests = tuple((start, huge - depth) for depth, start in starts.items())
    expected = reference(nxt, cost, requests)
    verify((nxt, cost, requests), expected)
    verify((nxt, cost, requests * 40), expected * 40)

    # End just before, on and after the return to the first regular stop.
    boundaries = []
    for depth, start in starts.items():
        route, _, entry = orbit(nxt, cost, start)
        period = len(route) - entry
        boundary = depth + ((huge - depth - 1) // period) * period
        boundaries.extend((start, boundary + delta) for delta in (-1, 0, 1))
    boundaries = tuple(boundaries)
    control = reference(nxt, cost, boundaries)
    verify((nxt, cost, boundaries), control)
    verify((nxt, cost, boundaries * 8), control * 8)

    # Distinct starts on one rotation, followed by repeated queries at
    # the first and last steps of a catch-up list.
    route, _, entry = orbit(nxt, cost, starts[7])
    ring = route[entry:]
    varied = tuple((start, huge - i) for i, start in enumerate(ring[:20]))
    varied += tuple((starts[7], k) for k in (0, 1, 6, 7, 8, 129, huge, huge))
    control = reference(nxt, cost, varied)
    verify((nxt, cost, varied), control)
    verify((nxt, cost, varied * 24), control * 24)


if __name__ == "__main__":
    module = load_workload(sys.argv[1])
    small_trials(module)
    long_trials(module)
