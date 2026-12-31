"""Validate glaze forecasts by recording short paths before adding doses."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def replay(nxt, cost, queries):
    replies = []
    for start, steps in queries:
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        final = path.pop()
        replies.append((final, sum(cost[state] for state in path)))
    return tuple(replies)


def hand_check():
    # Bands 0, 1 and 2 use 8 - 3 - 4 = 1 extra milligram per tile.
    # Proof bands 3 and 4 save 6. Purge band 5 costs 14 and resumes at 1.
    nxt = (1, 2, 0, 4, 0, 1)
    cost = (8, -3, -4, -12, 6, 14)
    queries = ((3, 0), (3, 1), (3, 2), (3, 5), (5, 3), (2, 7), (3, 5))
    expected = ((3, 0), (4, -12), (0, -6), (0, -5), (0, 7), (0, -2), (0, -5))
    assert direct(nxt, cost, queries) == replay(nxt, cost, queries) == expected


def checked(seed, n, m, horizon):
    sample = generate(seed, n, m, horizon)
    assert type(sample) is tuple and len(sample) == 3
    nxt, cost, queries = sample
    assert all(type(seq) is tuple for seq in sample)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    assert not m or queries[0][1] == horizon
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert sample == generate(seed, n, m, horizon)
    if n >= 40:
        # Two setup routes merge into a tile cycle with a common allowance.
        counts = [0] * n
        for target in nxt:
            counts[target] += 1
        assert counts.count(0) >= 2 and counts.count(2) >= 2
        assert min(cost) < 0 < max(cost)
    return sample


def invariant(a, b):
    assert a[:2] == b[:2]
    assert tuple(q[0] for q in a[2]) == tuple(q[0] for q in b[2])


def small_tests():
    sizes = (1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 26, 40, 63, 109, 218, 517)
    horizons = (0, 1, 2, 3, 7, 11, 18, 39, 64, 111, 204)
    trials = 0
    for seed in (-12345, -1, 0, 1, 2, 3, 4, 5, 9, 12, 59, 73, 133, 2**65 + 7):
        for n in sizes:
            m = (trials * 11 + 3) % 29
            horizon = horizons[trials % len(horizons)]
            data = checked(seed, n, m, horizon)
            invariant(data, checked(seed, n, m, horizon + 31))
            replies = direct(*data)
            assert type(replies) is tuple and len(replies) == m
            for pair in replies:
                assert type(pair) is tuple and len(pair) == 2
                assert type(pair[0]) is int and type(pair[1]) is int
            assert replies == replay(*data), (seed, n, m, horizon)
            trials += 1
    assert trials >= 180


def generation_only():
    for n, m in ((1, 8), (17, 0), (223, 29), (4097, 123)):
        data = checked(35, n, m, 10**15)
        invariant(data, checked(35, n, m, 0))
        invariant(data, checked(35, n, m, 10**15 - 1))
        if m > 1:
            assert any(k < 10**15 for _, k in data[2])
    a = checked(41, 1667, 48, 10**15)
    b = checked(42, 1667, 48, 10**15)
    assert a[0] != b[0] and a[1] != b[1]
    assert [q[0] for q in a[2]] != [q[0] for q in b[2]]


if __name__ == "__main__":
    hand_check()
    small_tests()
    generation_only()
