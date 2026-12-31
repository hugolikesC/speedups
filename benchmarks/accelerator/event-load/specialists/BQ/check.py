"""Check generated preview workloads and equal-boundary edge cases."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def per_tick(horizon, events):
    counts = Counter(sum(w for a, b, w in events if a <= t < b)
                     for t in range(horizon))
    return tuple(sorted(counts.items()))


def edges(horizon, events):
    # Retain each endpoint, including ties. Only a positive gap earns time.
    points = [(a, w) for a, _, w in events]
    points.extend((b, -w) for _, b, w in events)
    points.append((horizon, 0))
    totals = Counter()
    last = level = 0
    for t, delta in sorted(points):
        if last < t:
            totals[level] += t - last
        level += delta
        last = t
    assert level == 0
    return tuple(sorted(totals.items()))


def verify(data, expected):
    h, events = data
    result = solve(h, events)
    assert type(result) is tuple and result == expected, (h, len(events), result, expected)
    assert all(type(row) is tuple and len(row) == 2 and
               type(row[0]) is int and type(row[1]) is int and row[1] > 0
               for row in result)
    assert sum(d for _, d in result) == h
    assert sum(v * d for v, d in result) == sum((b - a) * w for a, b, w in events)


def main(path):
    spec = spec_from_file_location("preview_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)

    rng = Random(3117)
    for n in (0, 1, 2, 23, 24, 39, 40, 55, 56, 80, 120, 135, 136):
        for h in (0, 1, 2, 3, 7, 16, 63, 97, 151):
            data = workload.generate(rng.randrange(10**8), n, h)
            expected = per_tick(*data)
            assert workload.direct(*data) == expected
            verify(data, expected)
    for _ in range(175):
        data = workload.generate(rng.randrange(10**8), rng.randrange(90), rng.randrange(128))
        verify(data, per_tick(*data))

    for h, n in ((10**15, 1800), (10**15 - 33, 3), (2**49 + 7, 135),
                 (10**13 + 123, 931), (10**12, 489), (700, 1200), (1024, 1024)):
        data = workload.generate(rng.randrange(10**8), n, h)
        verify(data, edges(*data))

    h = 10**15
    jobs = ((0, h, 4), (0, h, -4), (h - 3, h, -2), (h - 2, h, 2), (h, h, 6))
    verify((h, jobs), ((-2, 1), (0, h - 1)))

    # Exercise both histogram edges and the general fallback outside them.
    for w in (-1064, 72, -1065, 73):
        jobs = tuple((t, t + 1, w if t == 650 else (t % 7) - 3) for t in range(701))
        verify((701, jobs), edges(701, jobs))
    for count in (566, 567, 568):
        jobs = tuple((t, t + 1, (t % 5) - 2) for t in range(count))
        for horizon in (count, count + 1):
            verify((horizon, jobs), edges(horizon, jobs))
    print("All preview, cancellation and histogram boundary checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one workload.py path")
    main(sys.argv[1])
