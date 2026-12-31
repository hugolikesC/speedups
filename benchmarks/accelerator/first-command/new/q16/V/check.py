"""Check the controller catalogue and the meaning of each returned total."""

from os.path import dirname
import sys

sys.path.insert(0, dirname(__file__))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and abs(x) <= 1000000 for x in cost)
    if m:
        assert queries[0][1] == horizon
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon


def trace(nxt, cost, start, steps):
    assert steps <= 700
    path = [start]
    while len(path) <= steps:
        path.append(nxt[path[-1]])
    return path[-1], sum(cost[x] for x in path[:-1])


def check_batch(seed, n, m, horizon, baseline):
    data = generate(seed, n, m, horizon)
    validate(data, n, m, horizon)
    assert generate(seed, n, m, horizon) == data
    nxt, cost, queries = data
    assert data[:2] == baseline[:2]
    assert tuple(q[0] for q in queries) == tuple(q[0] for q in baseline[2])
    if horizon <= 700:
        expected = tuple(trace(nxt, cost, start, steps) for start, steps in queries)
        result = direct(*data)
        assert type(result) is tuple and result == expected
        for pair in result:
            assert type(pair) is tuple and all(type(v) is int for v in pair)


def hand_worked():
    # Hourly schedule with fourteen setbacks, one transition and nine
    # staffed hours. A two-hour delayed opening rejoins at hour ten.
    nxt = tuple(range(1, 24)) + (0, 10, 24)
    cost = (-300,) * 7 + (120,) + (600,) * 9 + (-300,) * 7 + (-300, -300)
    queries = ((25, 0), (25, 1), (25, 2), (25, 3), (7, 2), (0, 24),
               (17, 24), (25, 3), (24, 2), (23, 3))
    # The daily offset total is 9*600 + 120 - 14*300 = 1320.
    expected = ((25, 0), (24, -300), (10, -600), (11, 0), (9, 720), (0, 1320),
                (17, 1320), (11, 0), (11, 300), (2, -900))
    assert direct(nxt, cost, queries) == expected


def check():
    hand_worked()
    checks = 0
    for seed in (-41, 0, 1, 79, 10**27 + 11):
        sizes = (1, 2, 7, 23, 24, 25, 47, 48, 49, 103, 167, 168, 240, 335, 336, 503)
        for i, n in enumerate(sizes):
            m = (1, 2, 7, 11)[(seed + i) % 4]
            baseline = generate(seed, n, m, 0)
            for horizon in (0, 1, 8, 41):
                check_batch(seed, n, m, horizon, baseline)
                checks += 1
        for n, m in ((31, 0), (1069, 17)):
            baseline = generate(seed, n, m, 0)
            check_batch(seed, n, m, 699, baseline)
            checks += 1
            for horizon in (10**15 - 1, 10**15):
                check_batch(seed, n, m, horizon, baseline)

    first = generate(3, 1069, 17, 0)
    other = generate(9, 1069, 17, 0)
    assert all(a != b for a, b in zip(first, other))
    assert min(first[1]) < 0 < max(first[1])
    assert len(set(first[0])) < len(first[0])
    assert checks >= 180
    print(checks, "direct checks plus hand example and large-horizon generation passed")


if __name__ == "__main__":
    check()
