"""Validate the shunting workload without replaying long horizons."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(seq) is tuple for seq in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(w) is int and 0 < w <= 1000000 for w in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        card, steps = pair
        assert type(card) is int and 0 <= card < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not queries or queries[0][1] == horizon


def check_rosters(nxt, cost):
    if len(nxt) == 1:
        assert nxt == (0,)
        return
    seen = [False] * len(nxt)
    rounds = 0
    for start in range(len(nxt)):
        if seen[start]:
            continue
        route = []
        x = start
        while not seen[x]:
            seen[x] = True
            route.append(x)
            x = nxt[x]
        if x in route:
            cycle = route[route.index(x):]
            assert len(cycle) >= 2 and len(cycle) % 2 == 0
            first = min(cycle)
            mid = first + len(cycle) // 2
            end = first + len(cycle)
            assert sorted(cycle) == list(range(first, end))
            assert cost[first:mid] == cost[mid:end]
            # Each round switches from pulling to delivering and back once.
            assert sum((v < mid) != (nxt[v] < mid) for v in cycle) == 2
            rounds += 1
    assert rounds >= 1
    if len(nxt) >= 70:
        assert rounds >= 2


def reference(nxt, cost, queries):
    result = []
    for start, steps in queries:
        route = [start]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        result.append((route[-1], sum(cost[card] for card in route[:-1])))
    return tuple(result)


def hand_check():
    # A five-wagon arrival covers 220 metres. The next round handles
    # three wagons over 200 metres and four over 325 metres twice each.
    nxt = (2, 0, 3, 1, 1)
    cost = (600, 1300, 600, 1300, 1100)
    queries = ((4, 0), (4, 1), (4, 2), (4, 5), (2, 3), (1, 6), (4, 5))
    expected = ((4, 0), (1, 1100), (0, 2400), (1, 4900), (0, 3200), (2, 5700), (1, 4900))
    assert direct(nxt, cost, queries) == reference(nxt, cost, queries) == expected


def check(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    schema(data, n, m, horizon)
    assert data == generate(seed, n, m, horizon)
    check_rosters(*data[:2])
    result = direct(*data)
    assert type(result) is tuple and result == reference(*data)
    for pair in result:
        assert type(pair) is tuple and all(type(value) is int for value in pair)

    long_data = generate(seed, n, m, 10**15)
    schema(long_data, n, m, 10**15)
    assert data[:2] == long_data[:2]
    assert all(a[0] == b[0] for a, b in zip(data[2], long_data[2]))


def main():
    hand_check()
    sizes = (1, 2, 3, 4, 7, 8, 13, 14, 19, 62, 69, 70, 87, 164, 231)
    horizons = (0, 1, 2, 5, 9, 20, 44, 97)
    for i, n in enumerate(sizes):
        for j in range(16):
            check(311 * i + j - 9, n, j, horizons[(i + j) % len(horizons)])

    a = generate(103, 1024, 128, 10**15)
    b = generate(104, 1024, 128, 10**15)
    for data in (a, b):
        schema(data, 1024, 128, 10**15)
        assert min(data[1]) < max(data[1])
        assert any(steps != 10**15 for _, steps in data[2])
    assert a[0] != b[0] and a[1] != b[1]
    assert any(x[0] != y[0] for x, y in zip(a[2], b[2]))
    print("Passed the hand example, 240 small cases and long-horizon generation.")


if __name__ == "__main__":
    main()
