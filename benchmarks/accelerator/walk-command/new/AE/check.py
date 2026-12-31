"""Validate exact query order and independence from the duration range."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def pairs(rows, count, n):
    assert type(rows) is tuple and len(rows) == count
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        x, y = row
        assert type(x) is int and 0 <= x < n
        assert type(y) is int


def checked(seed, n, m, horizon):
    job = generate(seed, n, m, horizon)
    assert type(job) is tuple and job == generate(seed, n, m, horizon)
    nxt, cost, requests = job
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -10**6 <= c <= 10**6 for c in cost)
    pairs(requests, m, n)
    if m:
        assert requests[0][1] == horizon
    assert all(horizon // 2 <= t <= horizon for _, t in requests)
    altered = generate(seed, n, m, 0 if horizon else 37)
    assert (nxt, cost) == altered[:2]
    assert [x for x, _ in requests] == [x for x, _ in altered[2]]
    return job


def reference(nxt, cost, requests):
    answers = []
    for origin, count in requests:
        route = [origin]
        while len(route) <= count:
            route.append(nxt[route[-1]])
        final = route.pop()
        answers.append((final, sum(cost[v] for v in route)))
    return tuple(answers)


def hand():
    # Paths from 4 and 5 merge at 3. One lap of 0, 1, 2 costs one second.
    nxt = (1, 2, 0, 2, 3, 3, 6)
    cost = (4, -6, 3, 8, -2, 5, -1)
    q = ((4, 0), (4, 1), (4, 2), (5, 4), (1, 3), (6, 7), (4, 5), (5, 4))
    expected = ((4, 0), (3, -2), (2, 6), (1, 20), (1, 1), (6, -7), (2, 7), (1, 20))
    assert direct(nxt, cost, q) == expected == reference(nxt, cost, q)


def main():
    hand()
    for i in range(252):
        n = (1, 2, 3, 9, 18, 39, 65, 140, 263)[i % 9]
        m = (0, 1, 3, 13, 32)[i % 5]
        horizon = (0, 1, 2, 5, 12, 37, 92)[i % 7]
        job = checked(i - 87, n, m, horizon)
        result = direct(*job)
        pairs(result, m, n)
        assert result == reference(*job), i

    for seed in (-2, 0, 17):
        checked(seed, 1, 4, 10**15)
        checked(seed, 29, 0, 10**15 - 1)
        nxt, cost, requests = checked(seed, 1024, 500, 10**15)
        assert min(cost) < 0 < max(cost)
        assert len(set(nxt)) < len(nxt)
        assert len({x for x, _ in requests}) > 1
        assert len({t for _, t in requests}) > 1
    a = generate(4, 159, 50, 43)
    b = generate(5, 159, 50, 43)
    assert all(left != right for left, right in zip(a, b))


if __name__ == "__main__":
    main()
