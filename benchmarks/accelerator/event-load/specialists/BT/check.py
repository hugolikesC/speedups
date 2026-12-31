"""Compare the circuit specialist with ungrouped checks."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("track_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def independent(horizon, events):
    # Test membership afresh for each constant span. No circuit grouping,
    # signed endpoint updates or storage indexed by the horizon is needed.
    cuts = {0, horizon}
    for start, end, _ in events:
        cuts.add(start)
        cuts.add(end)
    cuts = sorted(cuts)
    totals = {}
    for left, right in zip(cuts, cuts[1:]):
        load = sum(w for a, b, w in events if a <= left < b)
        totals[load] = totals.get(load, 0) + right - left
    return tuple(sorted(totals.items()))


def verify(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is int and type(duration) is int and duration > 0
    assert actual == expected, (horizon, len(events), actual, expected)
    assert sum(d for _, d in actual) == horizon
    assert sum(k * d for k, d in actual) == sum((b - a) * w for a, b, w in events)
    return actual


def main(path):
    workload = load_workload(path)
    practice = ((0, 12, 5), (1, 11, 8), (2, 8, 3),
                (2, 8, 3), (2, 8, 2), (7, 8, -4))
    saved = verify(12, practice, ((5, 2), (13, 4), (17, 1), (21, 5)))
    verify(12, ((2, 10, 40), (2, 10, -40)), ((0, 12),))
    verify(0, (), ())
    verify(10**15, (), ((0, 10**15),))

    rng = Random(104793)
    for i in range(300):
        h = rng.choice((0, 1, 2, 95, 96, 97, 192, rng.randrange(3, 480)))
        n = i if i < 30 else rng.randrange(122)
        horizon, events = workload.generate(rng.randint(-5000, 5000), n, h)
        assert horizon == h and len(events) == n
        expected = independent(h, events)
        assert expected == workload.direct(h, events)
        verify(h, events, expected)

    for h in (0, 1, 2, 13, 96, 1440, 10**15):
        for n in range(13):
            args = workload.generate(753, n, h)
            verify(*args, independent(*args))

    for h in (1343, 1344, 2048, 2049):
        for n in (1023, 1024, 1025):
            args = workload.generate(-n, n, h)
            verify(*args, workload.direct(*args))

    for h in (2**32 + 17, 2**47, 10**15 - 1, 10**15):
        for tail in range(6):
            args = workload.generate(112 + tail, 132 + tail, h)
            verify(*args, independent(*args))
    assert saved == ((5, 2), (13, 4), (17, 1), (21, 5))
    print('Passed tiny, threshold, cancellation and sparse horizon checks.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Pass the track workload.py as the sole argument.')
    main(sys.argv[1])
