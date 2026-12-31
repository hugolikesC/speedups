"""Check the inter-branch shipping generator and literal leg totals."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def verify_schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    # The lowest charge is one km without sorting, the highest is 32 km
    # with sorting, at opposite ends of the handling range.
    assert all(type(v) is int and -39 <= v <= 73 for v in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        stop, legs = query
        assert type(stop) is int and 0 <= stop < n
        assert type(legs) is int and horizon // 2 <= legs <= horizon
    if m:
        assert queries[0][1] == horizon


def check_routes(nxt):
    # Follow each new segment once. Every collection stop must reach the
    # circulating route in at most seven legs.
    distance = {}
    for start in range(len(nxt)):
        if start in distance:
            continue
        seen = {}
        path = []
        stop = start
        while stop not in seen and stop not in distance:
            seen[stop] = len(path)
            path.append(stop)
            stop = nxt[stop]
        if stop in seen:
            cut = seen[stop]
            cycle = path[cut:]
            assert len(cycle) >= 2 or len(nxt) == 1
            for member in cycle:
                distance[member] = 0
            path = path[:cut]
        for member in reversed(path):
            distance[member] = 1 + distance[nxt[member]]
    assert max(distance.values()) <= 7
    if len(nxt) >= 3:
        assert max(distance.values()) > 0


def itinerary(nxt, cost, queries):
    # Build each complete sequence first. Charge all but its final stop.
    answers = []
    for start, count in queries:
        assert count <= 61
        path = [start]
        while len(path) <= count:
            path.append(nxt[path[-1]])
        destination = path.pop()
        answers.append((destination, sum(cost[stop] for stop in path)))
    return tuple(answers)


def check_handworked():
    # Handling is 19 cents. Stops 0 and 3 approach dock 1 over 13 and
    # 16 km. The outbound and inbound shuttle distances are 8 and 7 km.
    nxt = (1, 2, 1, 1)
    cost = (10, -17, -8, 19)
    queries = ((0, 0), (0, 1), (0, 4), (3, 3), (0, 4), (1, 2), (2, 3))
    # Four legs from 0 visit 1, 2, 1, 2 and cost 10 - 17 - 8 - 17.
    want = ((0, 0), (1, 10), (2, -32), (1, -6), (2, -32), (1, -25), (1, -33))
    assert direct(nxt, cost, queries) == want == itinerary(nxt, cost, queries)


def check_series(seed, n, m, horizons, small):
    reference = None
    for horizon in horizons:
        data = generate(seed, n, m, horizon)
        verify_schema(data, n, m, horizon)
        assert generate(seed, n, m, horizon) == data
        nxt, cost, queries = data
        stable = (nxt, cost, tuple(start for start, _ in queries))
        if reference is None:
            reference = stable
            if small:
                check_routes(nxt)
        assert stable == reference
        if small:
            got = direct(*data)
            assert type(got) is tuple and got == itinerary(*data)
            for pair in got:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(v) is int for v in pair)


def main():
    check_handworked()
    for n in (1, 2, 3, 9, 17, 44, 99, 169):
        for seed, m in ((-93, 0), (0, 1), (11, 9), (383, 19), (99, 34)):
            check_series(seed, n, m, (0, 1, 2, 7, 23, 61), True)

    # Large horizons are generated and validated without walking the routes.
    check_series(7, 259, 91, (0, 10**12, 10**15 - 1, 10**15), False)
    nxt, cost, queries = generate(7, 259, 91, 10**15)
    assert len(set(nxt)) < len(nxt)
    assert min(cost) < 0 < max(cost)
    assert len({start for start, _ in queries}) > 1
    assert len({count for _, count in queries}) > 1
    other = generate(8, 259, 91, 10**15)
    assert nxt != other[0] and cost != other[1] and queries != other[2]
    print("Verified 240 small workloads, the hand calculation and large-horizon generation")


if __name__ == "__main__":
    main()
