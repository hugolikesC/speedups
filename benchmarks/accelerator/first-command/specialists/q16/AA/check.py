"""Verify complete beacon forecasts on short and very long voyages."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("beacon_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def doubling(nxt, cost, queries):
    """Compose exact blocks of one, two, four and more steps independently."""
    block = tuple(zip(nxt, cost))
    result = [(x, 0) for x, _ in queries]
    bit = 1
    limit = max((steps for _, steps in queries), default=0)
    while bit <= limit:
        for i, (_, steps) in enumerate(queries):
            if steps & bit:
                x, paid = result[i]
                y, gain = block[x]
                result[i] = y, paid + gain
        block = tuple((block[y][0], gain + block[y][1]) for y, gain in block)
        bit *= 2
    return tuple(result)


def check(data, expected):
    nxt, cost, queries = data
    actual = solve(*data)
    assert type(actual) is tuple and len(actual) == len(queries)
    assert actual == expected
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
    if queries:
        # Keep the first horizon and reorder the remaining saved starts.
        reordered = queries[:1] + queries[:0:-1] + queries[:1]
        assert solve(nxt, cost, reordered) == expected[:1] + expected[:0:-1] + expected[:1]


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the assigned workload.py as the only argument")
    app = load_workload(sys.argv[1])
    count = 0
    for seed in (-8, 0, 1, 919, 100000000000003):
        for n in (1, 2, 3, 4, 7, 16, 17, 49, 104, 225, 257):
            for horizon in (0, 1, 3, 6, 7, 16, 17, 34, 81):
                data = app.generate(seed, n, 1 + (n + seed) % 29, horizon)
                check(data, app.direct(*data))
                count += 1
    for n, m in ((1, 0), (31, 0), (1024, 1), (1091, 4), (2309, 1800)):
        data = app.generate(35, n, m, 43)
        check(data, app.direct(*data))
        count += 1

    # Reach previously explored routes partway through a long forecast.
    for seed in (7, 18, 27):
        nxt, cost, _ = app.generate(seed, 1023, 0, 40)
        queries = ((0, 40),) + tuple((x, t) for x in range(1023) for t in (20, 29, 40))
        data = nxt, cost, queries
        check(data, app.direct(*data))

    for seed, n, m in ((12, 1, 100), (22, 2, 13), (0, 47, 51), (73, 991, 3), (-33, 1151, 94)):
        data = app.generate(seed, n, m, 10**15)
        check(data, doubling(*data))
        nxt, cost, forecasts = data
        mixed = nxt, cost, ((0, 0), (n-1, 1), (0, 6)) + forecasts + ((0, 3),)
        check(mixed, doubling(*mixed))
        if n == 1:
            _, cost, queries = data
            assert solve(*data) == tuple((0, t*cost[0]) for _, t in queries)
    print(count, "generated short batches, three complete boards and five large horizons verified")


if __name__ == "__main__":
    main()
