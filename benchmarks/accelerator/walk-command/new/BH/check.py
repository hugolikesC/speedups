"""Validate input shapes, repeatability, replay order and departure charging."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and 0 < c <= 1_000_000 for c in cost)
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        x, t = q
        assert type(x) is type(t) is int and 0 <= x < n
        assert horizon // 2 <= t <= horizon
    assert not m or queries[0][1] == horizon


def literal(nxt, cost, requests):
    out = []
    for start, length in requests:
        path = [start]
        for _ in range(length):
            path.append(nxt[path[-1]])
        final = path.pop()
        out.append((final, sum(cost[stage] for stage in path)))
    return tuple(out)


def hand():
    # From 3, the first four departures take 60, 90, 180 and 100 ms.
    nxt = (1, 2, 0, 4, 2)
    cost = (100000, 50000, 180000, 60000, 90000)
    requests = ((3, 0), (3, 1), (3, 2), (3, 4), (1, 3), (3, 2))
    expected = ((3, 0), (4, 60000), (2, 150000), (1, 430000), (1, 330000), (2, 150000))
    assert direct(nxt, cost, requests) == expected
    assert literal(nxt, cost, requests) == expected
    assert direct((0,), (51000,), ((0, 5), (0, 0))) == ((0, 255000), (0, 0))
    assert direct(nxt, cost, ()) == ()


def invariant(a, b):
    assert a[:2] == b[:2]
    assert tuple(x for x, _ in a[2]) == tuple(x for x, _ in b[2])


def small():
    widths = (1, 2, 3, 4, 5, 6, 8, 11, 12, 13, 15, 19, 22, 31, 52, 73, 98, 243, 389, 492)
    for i, n in enumerate(widths):
        for j, horizon in enumerate((0, 1, 2, 3, 4, 5, 8, 11, 24, 37, 66, 103)):
            seed = (i - 8) * 179 + j
            m = (i + 7 * j) % 19
            data = generate(seed, n, m, horizon)
            schema(data, n, m, horizon)
            invariant(data, generate(seed, n, m, horizon + 9))
            answer = direct(*data)
            assert type(answer) is tuple and len(answer) == m
            assert all(type(pair) is tuple and len(pair) == 2
                       and all(type(v) is int for v in pair) for pair in answer)
            assert answer == literal(*data)
            assert data == generate(seed, n, m, horizon)


def large():
    limit = 10**15
    n, m = 2048, 1024
    data = generate(19, n, m, limit)
    schema(data, n, m, limit)
    invariant(data, generate(19, n, m, 0))
    assert data == generate(19, n, m, limit)
    other = generate(20, n, m, limit)
    assert all(a != b for a, b in zip(data, other))
    nxt, cost, requests = data
    incoming = [0] * n
    for y in nxt:
        incoming[y] += 1
    assert min(incoming) == 0 and max(incoming) >= 2
    assert len(set(cost)) > 10
    assert len({x for x, _ in requests}) > 1 and len({t for _, t in requests}) > 1
    # Generate each extreme independently to keep peak storage modest.
    schema(generate(-2, 200000, 7, limit), 200000, 7, limit)
    schema(generate(3, 17, 200000, limit), 17, 200000, limit)


if __name__ == "__main__":
    hand()
    small()
    large()
    print("Passed the hand case, 240 small checks and large input validation.")
