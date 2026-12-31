"""Check the route schema, dispatch starts and accumulated schedule changes."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and type(cost) is tuple
    assert len(nxt) == len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    # Each local run advances one block or returns to an earlier point.
    if n > 1:
        assert all(x == i + 1 or x < i for i, x in enumerate(nxt))
    assert all(seconds % 15 == 0 for seconds in cost)
    assert type(queries) is tuple and len(queries) == m
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        start, steps = request
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if queries:
        assert queries[0][1] == horizon


def itinerary(nxt, cost, queries):
    answers = []
    for start, count in queries:
        path = [start]
        while len(path) <= count:
            path.append(nxt[path[-1]])
        final = path.pop()
        answers.append((final, sum(cost[x] for x in path)))
    return tuple(answers)


def fixed_part(data):
    nxt, cost, queries = data
    return nxt, cost, tuple(start for start, _ in queries)


def hand_worked():
    # Blocks 4 and 3 lead to block 1 in two movements, saving 15 seconds.
    # One more circuit costs 75 seconds, giving 60 extra after five blocks.
    nxt = (1, 2, 0, 1, 3)
    cost = (30, -15, 60, -30, 15)
    queries = ((4, 0), (4, 1), (4, 2), (4, 5), (2, 4), (3, 3), (4, 5))
    expected = ((4, 0), (3, 15), (1, -15), (1, 60), (0, 135), (0, 15), (1, 60))
    assert direct(nxt, cost, queries) == expected
    assert itinerary(nxt, cost, queries) == expected


def check():
    hand_worked()
    for seed in (-55, 0, 1, 8, 31, 198, 2048, 91877):
        for n in (1, 2, 4, 5, 8, 16, 29, 57, 127, 193):
            for m, horizon in ((0, 11), (1, 0), (6, 1), (9, 8), (13, 37)):
                data = generate(seed, n, m, horizon)
                schema(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                other = generate(seed, n, m, 2 * horizon + 1)
                schema(other, n, m, 2 * horizon + 1)
                assert fixed_part(other) == fixed_part(data)
                got = direct(*data)
                assert type(got) is tuple and got == itinerary(*data)
                assert all(type(row) is tuple and len(row) == 2 for row in got)
                assert all(type(value) is int for row in got for value in row)

    # Only inspect generated inputs for the large horizon.
    large = generate(621, 1024, 300, 10**15)
    schema(large, 1024, 300, 10**15)
    assert large == generate(621, 1024, 300, 10**15)
    assert fixed_part(large) == fixed_part(generate(621, 1024, 300, 0))
    different = generate(622, 1024, 300, 10**15)
    schema(different, 1024, 300, 10**15)
    assert all(a != b for a, b in zip(fixed_part(large), fixed_part(different)))
    nxt, cost, queries = large
    assert len(set(nxt)) < len(nxt)
    assert min(cost) < 0 < max(cost)
    assert len({steps for _, steps in queries}) > 1
    assert len({start for start, _ in queries}) > 1


if __name__ == "__main__":
    check()
