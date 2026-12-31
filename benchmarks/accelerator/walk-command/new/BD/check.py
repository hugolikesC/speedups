"""Deterministic schema, horizon and exact departure checks."""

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
    assert all(type(c) is int and 0 < c <= 1000000 for c in cost)
    for item in queries:
        assert type(item) is tuple and len(item) == 2
        start, steps = item
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if queries:
        assert queries[0][1] == horizon


def reference(nxt, cost, start, steps):
    # Record each visited stop, then price every departure except the final state.
    path = [start]
    while len(path) <= steps:
        path.append(nxt[path[-1]])
    return path[-1], sum(cost[x] for x in path[:-1])


def check_small(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    validate(data, n, m, horizon)
    assert data == generate(seed, n, m, horizon)
    nxt, cost, queries = data
    answers = direct(*data)
    assert type(answers) is tuple and len(answers) == m
    for q, pair in zip(queries, answers):
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
        assert pair == reference(nxt, cost, *q), (seed, n, q)
    long = generate(seed, n, m, 10**15)
    validate(long, n, m, 10**15)
    assert long[:2] == (nxt, cost)
    assert all(a[0] == b[0] for a, b in zip(queries, long[2]))


def worked_example():
    # Tickets 4 and 5 cost 360 seconds together and resume at stop 2.
    # The routine 2, 1, 3, 0 costs 115 + 95 + 70 + 50 = 330 seconds.
    nxt = (2, 3, 1, 0, 5, 2)
    cost = (50, 95, 115, 70, 300, 60)
    queries = ((4, 0), (4, 1), (4, 2), (4, 3), (4, 6), (3, 4), (1, 5), (4, 2))
    expected = ((4, 0), (5, 300), (2, 360), (1, 475), (2, 690), (3, 330), (3, 425), (2, 360))
    assert direct(nxt, cost, queries) == expected


if __name__ == "__main__":
    worked_example()
    count = 0
    for seed in (-9182, 0, 1, 94857, 2**63 + 99):
        for n in (1, 2, 4, 8, 11, 16, 32, 84, 197, 365):
            for m, horizon in ((0, 5), (11, 0), (1, 1), (7, 2), (13, 19), (23, 91), (31, 401)):
                check_small(seed, n, m, horizon)
                count += 1
    a = generate(65, 4096, 512, 10**15)
    b = generate(66, 4096, 512, 10**15)
    for data in (a, b):
        validate(data, 4096, 512, 10**15)
        incoming = [0] * 4096
        for target in data[0]:
            incoming[target] += 1
        assert 0 in incoming and max(incoming) > 1
        assert any(t < 10**15 for _, t in data[2])
    assert a[:2] == generate(65, 4096, 0, 0)[:2]
    assert a[0] != b[0] and a[1] != b[1]
    assert any(x[0] != y[0] for x, y in zip(a[2], b[2]))
    print(count, "small cases, independent long-horizon checks and worked example passed")
