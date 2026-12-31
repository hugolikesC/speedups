"""Check roster invariants and count guest contact directly."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(payload, n, m, horizon):
    assert type(payload) is tuple and len(payload) == 3
    nxt, cost, queries = payload
    assert all(type(item) is tuple for item in payload)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(c) is int and 0 <= c + 10 <= 20 for c in cost)
    # Each station has exactly one incoming operator in the next block.
    assert len(set(nxt)) == n
    if n > 1:
        assert all(i != j for i, j in enumerate(nxt))
        assert min(cost) < 0 < max(cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, count = pair
        assert type(start) is int and 0 <= start < n
        assert type(count) is int and horizon // 2 <= count <= horizon
    if m:
        assert queries[0][1] == horizon


def count_minutes(nxt, cost, queries):
    answers = []
    for initial, blocks in queries:
        slot = initial
        remaining = blocks
        minutes = 0
        while remaining:
            minutes += 10 + cost[slot]
            slot = nxt[slot]
            remaining -= 1
        answers.append((slot, minutes - 10 * blocks))
    return tuple(answers)


def hand_example():
    # Two phases with three stations. Starting at slot 0 visits
    # 0, 4, 2, 3, 1, 5 for 16+5+11+18+4+12 = 66 guest minutes.
    nxt = (4, 5, 3, 1, 2, 0)
    cost = (6, -6, 1, 8, -5, 2)
    queries = ((0, 0), (0, 1), (0, 2), (0, 6), (4, 2), (0, 2), (1, 1))
    expected = ((0, 0), (4, 6), (2, 1), (0, 6), (3, -4), (2, 1), (5, -6))
    assert direct(nxt, cost, queries) == expected == count_minutes(nxt, cost, queries)


def stable(seed, n, m, horizon, other_horizon):
    one = generate(seed, n, m, horizon)
    two = generate(seed, n, m, other_horizon)
    schema(one, n, m, horizon)
    schema(two, n, m, other_horizon)
    assert one == generate(seed, n, m, horizon)
    assert one[:2] == two[:2]
    assert [x for x, _ in one[2]] == [x for x, _ in two[2]]
    return one


def small_checks():
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 17, 23, 37,
             42, 59, 73, 80, 99, 124, 210, 376)
    for i, seed in enumerate((-11, -1, 0, 1, 2, 7, 19, 61, 9182, 2**50)):
        for j, n in enumerate(sizes):
            m = (i + j * 3) % 23
            horizon = (0, 1, 2, 5, 12, 24, 75, 121)[(i + j) % 8]
            data = stable(seed, n, m, horizon, 127 - horizon)
            replies = direct(*data)
            assert type(replies) is tuple and len(replies) == m
            for pair in replies:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(v) is int for v in pair)
            assert replies == count_minutes(*data), (seed, n, m, horizon)


def generation_only():
    stable(17, 1, 0, 10**15, 1)
    stable(18, 8, 3, 10**15 - 1, 2)
    a = stable(100, 4096, 256, 10**15, 0)
    b = stable(101, 4096, 256, 10**15, 0)
    assert a[0] != b[0] and a[1] != b[1]
    assert [x for x, _ in a[2]] != [x for x, _ in b[2]]


if __name__ == "__main__":
    hand_example()
    small_checks()
    generation_only()
    print("Verified hand example, 240 small rosters and large-horizon generation")
