"""Check the immutable workload, resumption order and signed departures."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(row) is tuple for row in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon


def reference(nxt, cost, queries):
    result = []
    for current, left in queries:
        balance = 0
        while left:
            current, balance = nxt[current], balance + cost[current]
            left -= 1
        result.append((current, balance))
    return tuple(result)


def answers(data, expected):
    actual = direct(*data)
    assert type(actual) is tuple and len(actual) == len(expected)
    for item in actual:
        assert type(item) is tuple and len(item) == 2
        assert all(type(v) is int for v in item)
    assert actual == expected


def worked():
    # The preparations converge at 2. A full pass from 3 costs 460000.
    # From 0, two setup departures add 155000 before the first pass.
    data = ((2, 2, 3, 4, 5, 3),
            (35000, -25000, 120000, -80000, 40000, 500000),
            ((0, 0), (0, 1), (0, 2), (1, 3), (0, 5), (3, 2), (5, 4), (0, 5)))
    expected = ((0, 0), (2, 35000), (3, 155000), (4, 15000),
                (3, 615000), (5, -40000), (3, 960000), (3, 615000))
    answers(data, expected)
    assert reference(*data) == expected


def check_setting(seed, n, m):
    previous = None
    for horizon in (0, 1, 7, 28, 79, 10**15 - 1, 10**15):
        data = generate(seed, n, m, horizon)
        schema(data, n, m, horizon)
        assert data == generate(seed, n, m, horizon)
        nxt, cost, queries = data
        identity = (nxt, cost, tuple(start for start, _ in queries))
        if previous is not None:
            assert identity == previous
        previous = identity
        if horizon < 100:
            answers(data, reference(*data))


def check():
    worked()
    sizes = (1, 2, 3, 4, 7, 9, 13, 14, 17, 20, 31, 47, 64, 92, 127, 225, 319, 513)
    seeds = (0, 1, -73, 812, 10**24 + 39)
    for seed in seeds:
        for n in sizes:
            check_setting(seed, n, 17)
        check_setting(seed, 89, 0)
        check_setting(seed, 43, 1)

    # Inspect a longer library without replaying the long horizon.
    graphs = set()
    for seed in seeds:
        data = generate(seed, 2048, 191, 10**15)
        schema(data, 2048, 191, 10**15)
        nxt, cost, queries = data
        incoming = [0] * len(nxt)
        for child in nxt:
            incoming[child] += 1
        assert 0 in incoming and max(incoming) >= 2
        assert min(cost) < 0 < max(cost)
        assert len({start for start, _ in queries}) > 1
        graphs.add((nxt, cost))
    assert len(graphs) == len(seeds)
    print("All checks passed")


if __name__ == "__main__":
    check()
