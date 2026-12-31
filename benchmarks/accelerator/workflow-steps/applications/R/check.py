"""Check route generation and literal book trolley accounting."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate, direct


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and 1 <= x <= 1000000 for x in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        x, k = query
        assert type(x) is int and 0 <= x < n
        assert type(k) is int and horizon // 2 <= k <= horizon
    if m:
        assert queries[0][1] == horizon


def independent(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        route = [start]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        destination = route.pop()
        answers.append((destination, sum(cost[stop] for stop in route)))
    return tuple(answers)


def hand_example():
    # Two intake points 4 and 5 share lift 3. A round from desk 0
    # through bays 1 and 2 costs 12 + 7 + 9 = 28 seconds.
    nxt = (1, 2, 0, 0, 3, 3)
    cost = (12, 7, 9, 15, 6, 8)
    jobs = ((4, 0), (4, 1), (4, 2), (4, 5), (5, 4), (1, 6), (4, 2))
    expected = ((4, 0), (3, 6), (0, 21), (0, 49), (2, 42), (1, 56), (0, 21))
    assert direct(nxt, cost, jobs) == expected == independent(nxt, cost, jobs)


def same_routes(a, b):
    assert a[:2] == b[:2]
    assert tuple(x for x, _ in a[2]) == tuple(x for x, _ in b[2])


def small_checks():
    seeds = (-81, -1, 0, 1, 3, 7, 40, 921, 25018, 2**70 + 1)
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
             16, 21, 29, 43, 65, 77, 111, 179, 205, 260)
    for i, seed in enumerate(seeds):
        for j, n in enumerate(sizes):
            m = (7 * i + j) % 20
            horizon = (0, 1, 2, 7, 17, 35, 62)[(i + j) % 7]
            args = generate(seed, n, m, horizon)
            validate(args, n, m, horizon)
            assert args == generate(seed, n, m, horizon)
            alternative = generate(seed, n, m, 63 - horizon)
            validate(alternative, n, m, 63 - horizon)
            same_routes(args, alternative)
            result = direct(*args)
            assert type(result) is tuple and len(result) == m
            for pair in result:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(v) is int for v in pair)
            assert result == independent(*args), (seed, n, m, horizon)


def large_generation():
    horizon = 10**15
    for n, m in ((1, 0), (1, 1), (31, 2), (2048, 500)):
        data = generate(32, n, m, horizon)
        validate(data, n, m, horizon)
        same_routes(data, generate(32, n, m, 0))
        assert data == generate(32, n, m, horizon)
        if n == 2048:
            # Different seeds can change the network and dispatch points.
            other = generate(71, n, m, horizon)
            assert data[0] != other[0] and data[1] != other[1]
            assert [x for x, _ in data[2]] != [x for x, _ in other[2]]


if __name__ == "__main__":
    hand_example()
    small_checks()
    large_generation()
    print("Verified one hand example, 220 small cases and large-horizon generation")
