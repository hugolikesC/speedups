"""Verify the ticket specialist with two independent histogram controls."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def application(filename):
    source = Path(filename)
    if source.name != "workload.py":
        raise ValueError("expected the designated workload.py")
    spec = spec_from_file_location("ticket_workload", source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def per_tick(horizon, records):
    counts = {}
    for tick in range(horizon):
        size = sum(group for a, b, group in records if a <= tick < b)
        counts[size] = counts.get(size, 0) + 1
    return tuple(sorted(counts.items()))


def by_boundary(horizon, records):
    # General event aggregation without the queue ordering assumption.
    changes = {0: 0, horizon: 0}
    for a, b, size in records:
        changes[a] = changes.get(a, 0) + size
        changes[b] = changes.get(b, 0) - size
    times = sorted(changes)
    counts = {}
    size = 0
    for a, b in zip(times, times[1:]):
        size += changes[a]
        counts[size] = counts.get(size, 0) + b-a
    return tuple(sorted(counts.items()))


def verify(horizon, events, expected):
    before = tuple(tuple(row) for row in events)
    result = solve(horizon, events)
    assert events == before
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert result == expected, (horizon, len(events), result, expected)
    assert sum(d for _, d in result) == horizon
    assert sum(q*d for q, d in result) == sum(p*(b-a) for a, b, p in events)


def manual():
    verify(0, ((0, 0, 3),), ())
    verify(17, (), ((0, 17),))
    verify(17, ((1, 1, 4), (16, 16, 3)), ((0, 17),))
    # Four people arriving as four leave cancel at the boundary.
    verify(8, ((3, 6, 4), (1, 3, 4), (3, 3, 2)), ((0, 3), (4, 5)))
    # Arrival ties appear in reverse call order in the input.
    waits = ((4, 8, 6), (1, 5, 5), (1, 4, 2), (2, 5, 1), (3, 6, 3))
    verify(9, waits, ((0, 2), (6, 2), (7, 1), (8, 1), (9, 1), (11, 1), (15, 1)))
    # A synthetic upper-bound test. Tied shows must never be added together.
    verify(2, ((1, 2, 6), (0, 1, 6))*219, ((1314, 2),))


def trial(app, seed, n, horizon, small):
    h, rows = app.generate(seed, n, horizon)
    assert h == horizon and len(rows) == n
    ordered = sorted(rows)
    assert all(left[1] <= right[1] for left, right in zip(ordered, ordered[1:]))
    assert all(1 <= people <= 6 for _, _, people in rows)
    independent = by_boundary(h, rows)
    if small:
        assert independent == per_tick(h, rows) == app.direct(h, rows)
    verify(h, rows, independent)


def main(filename):
    app = application(filename)
    manual()
    rng = Random(40121)
    for n in (0, 1, 2, 3, 5, 12, 25, 45, 46, 67, 88, 110, 155, 219, 220, 295):
        for h in (0, 1, 2, 3, 4, 7, 11, 16, 27, 43, 69, 95, 108, 163, 197, 257):
            trial(app, rng.randrange(1 << 30), n, h, True)
    for seed, count, horizon in ((3, 11, 10**15), (8, 219, 10**15-1),
                                 (29, 731, 2**46+55), (52, 1913, 10**14+3)):
        trial(app, seed, count, horizon, False)
    print("256 small trials, four large horizons and hand checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one workload.py argument")
    main(sys.argv[1])
