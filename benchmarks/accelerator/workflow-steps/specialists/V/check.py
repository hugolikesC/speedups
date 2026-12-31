"""Validate café replays with literal stepping and separate cycle accounting."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("ticket_workload", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def orbit(nxt, cost, start, steps):
    # Use only equality of repeated states. Numbering and ticket
    # boundaries play no role in this calculation.
    seen = {}
    path = []
    x = start
    while x not in seen:
        seen[x] = len(path)
        path.append(x)
        x = nxt[x]
    first = seen[x]
    if steps < first:
        return path[steps], sum(cost[y] for y in path[:steps])
    turns, rest = divmod(steps - first, len(path) - first)
    cycle = sum(cost[y] for y in path[first:])
    partial = sum(cost[y] for y in path[:first + rest])
    return path[first + rest], turns * cycle + partial


def verify(nxt, cost, queries, expected):
    answers = solve(nxt, cost, queries)
    assert type(answers) is tuple and len(answers) == len(queries)
    for i, pair in enumerate(answers):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (len(nxt), i, queries[i], pair, expected[i])


def small(workload):
    rng = Random(607513)
    for trial in range(300):
        n = rng.randrange(1, 241)
        m = rng.randrange(1, 18)
        horizon = (0, 1, 2, 6, 7, 17, 77, 158, 283, 421)[trial % 10]
        data = workload.generate(rng.randrange(-100000, 100000), n, m, horizon)
        verify(*data, workload.direct(*data))

    for n, m in ((1, 0), (1, 7), (2, 3), (1501, 4), (1987, 17)):
        data = workload.generate(-806, n, m, 317)
        verify(*data, workload.direct(*data))


def boundaries(workload):
    nxt, cost, _ = workload.generate(48331, 1199, 0, 0)
    queries = []
    begin = 0
    resets = groups = 0
    for stop, dest in enumerate(nxt, 1):
        if dest != stop:
            width = stop - begin
            if dest == begin:
                assert width <= 336
                base, regular_end = begin, stop
                resets += 1
            else:
                assert base <= dest < regular_end and width <= 42
                groups += 1
            # Check the same endpoints as a sparse job and within one
            # larger indexed job, including the second reset exactly.
            two_resets = width + regular_end - dest
            part = ((begin, 721),) + tuple(
                (begin, distance + delta)
                for distance in (width, two_resets) for delta in (-1, 0, 1)
            )
            verify(nxt, cost, part, workload.direct(nxt, cost, part))
            queries.extend(part)
            queries.extend(((stop - 1, 1), (stop - 1, 2)))
            begin = stop
    assert begin == len(nxt) and resets > 1 and groups > 1
    queries = ((0, 0), *queries, queries[1])
    verify(nxt, cost, queries, workload.direct(nxt, cost, queries))


def long_walks(workload):
    for seed, n, m in ((77, 1, 3), (-2, 5, 1), (39, 1141, 5), (871, 2437, 93)):
        nxt, cost, queries = workload.generate(seed, n, m, 10**15)
        expected = tuple(orbit(nxt, cost, x, k) for x, k in queries)
        verify(nxt, cost, queries, expected)

        # Include a short first request, duplicate answers and mixed horizons.
        mixed = ((0, 0), queries[0], (n - 1, 1), *reversed(queries), queries[0])
        verify(nxt, cost, mixed, tuple(orbit(nxt, cost, x, k) for x, k in mixed))


if __name__ == "__main__":
    workload = load_workload(sys.argv[1])
    small(workload)
    boundaries(workload)
    long_walks(workload)
