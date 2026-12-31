"""Validate the synthetic ticket replay and check small elapsed times."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and 0 < x <= 1000000 for x in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(start for start, _ in queries)


def replay(data):
    nxt, cost, queries = data
    expected = []
    for start, steps in queries:
        assert steps <= 100
        visited = [start]
        while len(visited) <= steps:
            visited.append(nxt[visited[-1]])
        expected.append((visited[-1], sum(cost[x] for x in visited[:-1])))
    actual = direct(nxt, cost, queries)
    assert type(actual) is tuple and actual == tuple(expected)
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)


def hand_worked():
    # A group takes 10 + 16 seconds. Then one repeating counter ticket
    # takes 12 + 24 + 6 seconds. Stop before charging the next stage.
    nxt = (1, 2, 0, 4, 0)
    cost = (12, 24, 6, 10, 16)
    queries = ((3, 0), (3, 1), (3, 2), (3, 4), (2, 4), (3, 5), (3, 4))
    expected = ((3, 0), (4, 10), (0, 26), (2, 62), (0, 48), (0, 68), (2, 62))
    assert direct(nxt, cost, queries) == expected
    replay((nxt, cost, queries))


def small():
    for i in range(240):
        seed = (i - 101) * 104729
        n, m, horizon = 1 + 47 * i % 157, 7 * i % 23, 19 * i % 61
        data = generate(seed, n, m, horizon)
        signature = validate(data, n, m, horizon)
        assert data == generate(seed, n, m, horizon)
        replay(data)
        other = generate(seed, n, m, horizon + 13)
        assert signature == validate(other, n, m, horizon + 13)
        replay(other)
    for n in range(1, 10):
        for horizon in (0, 1, 17):
            data = generate(-11, n, 5, horizon)
            validate(data, n, 5, horizon)
            replay(data)


def large_horizon():
    # Inspect only generated data. No long walks are executed.
    n, m, horizon = 2048, 137, 10**15
    data = generate(37, n, m, horizon)
    signature = validate(data, n, m, horizon)
    assert data == generate(37, n, m, horizon)
    assert signature == validate(generate(37, n, m, 0), n, m, 0)
    second = validate(generate(38, n, m, horizon), n, m, horizon)
    assert all(x != y for x, y in zip(signature, second))
    nxt, seconds, starts = signature
    assert len(set(nxt)) < n and all(x != i for i, x in enumerate(nxt))
    assert len(set(seconds)) > 8 and len(set(starts)) > 20
    assert len({steps for _, steps in data[2]}) > 20


if __name__ == "__main__":
    hand_worked()
    small()
    large_horizon()
