"""Compare both planning paths with direct dispatches and a general orbit oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("dispatch", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def orbit_answer(nxt, cost, request):
    # Follow arbitrary state IDs until repetition, without assuming the
    # generated indexing scheme or any bound on the length of a feeder.
    start, steps = request
    seen = {}
    trail = []
    state = start
    while state not in seen:
        seen[state] = len(trail)
        trail.append(state)
        state = nxt[state]
    entry = seen[state]
    cycle = trail[entry:]
    initial = min(steps, entry)
    laps, extra = divmod(steps - initial, len(cycle))
    total = sum(cost[s] for s in trail[:initial])
    total += laps * sum(cost[s] for s in cycle)
    total += sum(cost[s] for s in cycle[:extra])
    return trail[initial + extra], total


def verify(data, expected):
    nxt, cost, queries = data
    result = solve(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries) == len(expected)
    for query, got, want in zip(queries, result, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is int and type(got[1]) is int
        assert got == want, (len(nxt), query, got, want)


def direct_checks(app):
    rng = Random(780519)
    for trial in range(288):
        n = rng.choice((1, 2, 3, 7, 20, 36, 63, 97, 153, 1031))
        m = rng.choice((0, 1, 2, 7, 31, n // 6, n // 6 + 1, 69))
        horizon = trial if trial < 8 else rng.randrange(140)
        data = app.generate(rng.randrange(-50000, 50000), n, m, horizon)
        verify(data, app.direct(*data))

    # Try every start, including inspections that are typically only visited
    # in transit. Compare short calls with the same requests in a dense batch.
    for seed in (3, 16, 29):
        nxt, cost, _ = app.generate(seed, 113, 0, 0)
        requests = []
        for start in range(len(nxt)):
            batch = tuple((start, k) for k in (0, 1, 2, 3, 4, 5, 17, 36, 37, 92, 3))
            data = nxt, cost, batch
            verify(data, app.direct(*data))
            requests.extend(batch)
        data = nxt, cost, tuple(reversed(requests))
        verify(data, app.direct(*data))


def large_checks(app):
    horizon = 10**15
    for seed, n in ((-37, 1), (7, 2), (19, 1031), (89, 2053)):
        for m in (1, 7, n // 6, n // 6 + 1, 431):
            data = app.generate(seed, n, m, horizon)
            nxt, cost, queries = data
            expected = tuple(orbit_answer(nxt, cost, q) for q in queries)
            verify(data, expected)

    nxt, cost, _ = app.generate(8905, 1027, 0, 0)
    yard = next(i for i, j in enumerate(nxt) if nxt[j] < j < i)
    gate = nxt[yard]
    depot = nxt[gate]
    requests = tuple((s, k) for k in (horizon, 0, 1, 2, 3, horizon - 1, horizon)
                     for s in (yard, gate, depot, gate - 1))
    expected = tuple(orbit_answer(nxt, cost, q) for q in requests)
    verify((nxt, cost, requests), expected)
    verify((nxt, cost, requests * 8), expected * 8)

    # Interleave remote tours, including their final stops and all feeders.
    requests = tuple((s, horizon - s) for offset in range(41)
                     for s in range(offset, len(nxt), 41))
    expected = tuple(orbit_answer(nxt, cost, q) for q in requests)
    verify((nxt, cost, requests), expected)
    for begin in range(0, len(nxt), 41):
        batch = slice(begin, begin + 41)
        verify((nxt, cost, requests[batch]), expected[batch])


if __name__ == "__main__":
    workload = load_workload(sys.argv[1])
    direct_checks(workload)
    large_checks(workload)
