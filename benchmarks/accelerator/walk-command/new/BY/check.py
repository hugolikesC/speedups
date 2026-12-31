"""Small exact controls for bookbinding schedule variance."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(v) is int and abs(v) <= 10**6 for v in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        x, steps = pair
        assert type(x) is int and 0 <= x < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not queries or queries[0][1] == horizon
    return nxt, cost, tuple(x for x, _ in queries)


def verify_small(data):
    nxt, cost, queries = data
    replies = direct(*data)
    assert type(replies) is tuple and len(replies) == len(queries)
    for (x, length), reply in zip(queries, replies):
        assert type(reply) is tuple and len(reply) == 2
        assert all(type(v) is int for v in reply)
        path = [x]
        while len(path) <= length:
            path.append(nxt[path[-1]])
        assert reply == (path[-1], sum(cost[v] for v in path[:-1]))


def main():
    # The path 4, 2, 3, 1, 0 charges 750 + 300 - 500 - 900 = -350.
    hand = ((2, 0, 3, 1, 2), (1250, -900, 300, -500, 750),
            ((4, 4), (4, 0), (3, 1), (0, 4), (1, 2), (4, 4)))
    assert direct(*hand) == ((0, -350), (4, 0), (1, -500), (0, 150), (2, 350), (0, -350))
    checks = 0
    for seed in (-9, 0, 1, 71, 10**28 + 1):
        for n in (1, 2, 3, 4, 7, 8, 17, 63, 127, 281):
            m = 1 + (seed + n) % 15
            huge = generate(seed, n, m, 10**15)
            invariant = validate(huge, n, m, 10**15)
            assert huge == generate(seed, n, m, 10**15)
            for horizon in (0, 1, 5, 19, 64):
                data = generate(seed, n, m, horizon)
                assert validate(data, n, m, horizon) == invariant
                assert data == generate(seed, n, m, horizon)
                verify_small(data)
                checks += 1
    empty = generate(5, 37, 0, 2)
    validate(empty, 37, 0, 2)
    verify_small(empty)
    wide = generate(37, 4096, 1200, 10**15)
    nxt, cost, starts = validate(wide, 4096, 1200, 10**15)
    assert min(cost) < 0 < max(cost) and len(set(starts)) > 1
    assert len(set(nxt)) < len(nxt)
    assert nxt != generate(38, 4096, 0, 0)[0]
    assert checks >= 180
    print(checks, "small cases, hand ledger, empty batch and long-horizon inputs verified")


if __name__ == "__main__":
    main()
