"""Check the freight specialist against direct dispatches and repeated states."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def trajectory(nxt, car):
    # Follow a single dispatch until it repeats. This calculation needs no
    # assumptions about numbering, feeder direction or lengths of routes.
    first, order = {}, []
    while car not in first:
        first[car] = len(order)
        order.append(car)
        car = nxt[car]
    return order, first[car]


def orbit(nxt, cost, car, steps):
    order, cut = trajectory(nxt, car)
    if steps < cut:
        return order[steps], sum(cost[v] for v in order[:steps])
    lead = sum(cost[v] for v in order[:cut])
    ring = order[cut:]
    laps, extra = divmod(steps - cut, len(ring))
    total = lead + laps * sum(cost[v] for v in ring)
    return ring[extra], total + sum(cost[v] for v in ring[:extra])


def verify(data, expected):
    actual = solve(*data)
    assert type(actual) is tuple and len(actual) == len(expected) == len(data[2])
    for request, result, reference in zip(data[2], actual, expected):
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is type(result[1]) is int
        assert result == reference, (request, result, reference)


def main():
    spec = importlib.util.spec_from_file_location("workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for i in range(240):
        n = 1 + (37 * i) % 131
        m = (7 * i + 3) % 23
        horizon = (11 * i) % 67
        data = workload.generate(i - 120, n, m, horizon)
        verify(data, workload.direct(*data))

    # Visit every dispatch, including those missed by random starts.
    # These lengths cover feeder entries and whole round trips.
    nxt, cost, _ = workload.generate(52, 89, 0, 0)
    queries = tuple((s, k) for s in range(len(nxt)) for k in range(40))
    data = nxt, cost, queries + queries[::57]
    verify(data, workload.direct(*data))
    verify((nxt, cost, ()), ())

    for m in (1, 2, 3, 4, 211):
        data = workload.generate(73, 4097, m, 23)
        verify(data, workload.direct(*data))

    # Stop within a shop transfer, exactly at its first regular departure
    # and one step beyond it. Exercise sparse and indexed queries together.
    nxt, cost, _ = workload.generate(4, 4097, 0, 0)
    depth, start = max((trajectory(nxt, u)[1], u) for u in range(len(nxt)))
    assert depth >= 5
    edge = tuple((start, k) for k in range(depth + 2))
    for requests in (edge, edge * 32):
        data = nxt, cost, requests
        verify(data, workload.direct(*data))

    limit = 10**15
    for n, m in ((1, 13), (2, 19), (73, 1), (4097, 7), (4097, 257)):
        nxt, cost, queries = workload.generate(-11, n, m, limit)
        first = queries[0][0]
        mixed = queries + ((first, 0), (first, 4), (first, 5),
                           (first, limit - 1), queries[0])
        verify((nxt, cost, mixed), tuple(orbit(nxt, cost, *q) for q in mixed))
    print("Passed 240 small trials, boundary and directory checks, and five long batches.")


if __name__ == "__main__":
    main()
