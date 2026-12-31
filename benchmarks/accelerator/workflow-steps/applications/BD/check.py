"""Check waypoint schedules against a separate elapsed-time calculation."""

from collections import Counter
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -10000 < c <= 1000000 for c in cost)
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        start, count = request
        assert type(start) is type(count) is int and 0 <= start < n
        assert horizon // 2 <= count <= horizon
    if queries:
        assert queries[0][1] == horizon


def elapsed(nxt, cost, queries):
    durations = [10000 + delta for delta in cost]
    results = []
    for start, count in queries:
        assert count <= 80
        point = start
        milliseconds = 0
        remaining = count
        while remaining:
            milliseconds += durations[point]
            point = nxt[point]
            remaining -= 1
        results.append((point, milliseconds - count * 10000))
    return tuple(results)


def verify(seed, n, m, horizon):
    sample = generate(seed, n, m, horizon)
    schema(sample, n, m, horizon)
    assert sample == generate(seed, n, m, horizon)
    other = generate(seed, n, m, horizon + 11)
    schema(other, n, m, horizon + 11)
    assert sample[:2] == other[:2]
    assert tuple(x for x, _ in sample[2]) == tuple(x for x, _ in other[2])
    got = direct(*sample)
    assert type(got) is tuple and got == elapsed(*sample)
    for pair in got:
        assert type(pair) is tuple and all(type(x) is int for x in pair)


def main():
    # Starting at the approach, four actions take 6 + 13 + 11 + 9 seconds.
    # The robot returns to waypoint 1 one second ahead of its plan.
    hand = ((1, 2, 0, 1), (-1000, 3000, 1000, -4000),
            ((3, 4), (1, 2), (3, 0), (0, 3), (3, 4)))
    assert direct(*hand) == elapsed(*hand) == (
        (1, -1000), (0, 4000), (3, 0), (0, 3000), (1, -1000))

    sizes = tuple(range(1, 49)) + (49, 71, 72, 73, 95, 191, 192, 215, 216, 391)
    for j, seed in enumerate((-7103, 0, 1, 1917, 2**60 + 15)):
        for i, n in enumerate(sizes):
            verify(seed, n, (i + 3*j) % 15, (3*i + j) % 41)
    verify(18, 7, 6, 0)
    verify(81, 1, 1, 80)

    # Generate only at the largest horizon. Check the same physical starts
    # against a zero-horizon run without simulating either batch.
    long = generate(867, 1801, 400, 10**15)
    schema(long, 1801, 400, 10**15)
    short = generate(867, 1801, 400, 0)
    assert long[:2] == short[:2]
    assert all(a[0] == b[0] for a, b in zip(long[2], short[2]))
    nxt, cost, queries = long
    assert min(cost) < 0 < max(cost)
    assert max(Counter(nxt).values()) >= 2
    assert any(x == i - 1 for i, x in enumerate(nxt))
    assert any(x == i + 1 for i, x in enumerate(nxt))
    assert len(set(k for _, k in queries)) > 1
    changed = generate(868, 1801, 400, 0)
    assert all(a != b for a, b in zip(short, changed))
    print("Verified 292 small inputs, the hand route and large-horizon generation")


if __name__ == "__main__":
    main()
