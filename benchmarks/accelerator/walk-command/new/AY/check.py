"""Check seasonal review inputs and exact ordered answers."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def pairs(rows, size):
    assert type(rows) is tuple and len(rows) == size
    for pair in rows:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1_000_000 <= c <= 1_000_000 for c in cost)
    pairs(queries, m)
    assert all(0 <= x < n and horizon // 2 <= t <= horizon for x, t in queries)
    if queries:
        assert queries[0][1] == horizon
    if n == 1:
        # No shelf space. Only shortage credits remain.
        assert nxt == (0,) and cost[0] > 0
    if n == 2:
        # The sole carton sells in either state. Only the empty shelf
        # triggers one purchase and the associated delivery fee.
        assert nxt == (0, 0)
        assert 3000 <= cost[0] - cost[1] <= 9500


def trace(nxt, cost, queries):
    results = []
    for start, count in queries:
        route = [start]
        while len(route) <= count:
            route.append(nxt[route[-1]])
        end = route.pop()
        results.append((end, sum(cost[position] for position in route)))
    return tuple(results)


def hand_check():
    # The three-state rotation costs 850 cents. Starting at 4 and
    # leaving states 4, 3 and 1 instead costs -25 + 75 - 400 cents.
    nxt = (1, 2, 0, 1, 3)
    cost = (1200, -400, 50, 75, -25)
    queries = ((4, 0), (0, 3), (4, 3), (0, 4), (2, 5), (4, 3))
    expected = ((4, 0), (0, 850), (2, -350), (1, 2050), (1, 2100), (2, -350))
    assert direct(nxt, cost, queries) == expected == trace(nxt, cost, queries)


def instance(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    schema(data, n, m, horizon)
    assert generate(seed, n, m, horizon) == data
    other_horizon = 0 if horizon else 29
    other = generate(seed, n, m, other_horizon)
    schema(other, n, m, other_horizon)
    assert data[:2] == other[:2]
    assert tuple(x for x, _ in data[2]) == tuple(x for x, _ in other[2])
    return data


def main():
    hand_check()
    sizes = (1, 2, 3, 5, 6, 11, 12, 13, 25, 52, 77, 78, 79, 117, 156,
             211, 312, 511, 707, 1493, 2047)
    horizons = (0, 1, 2, 6, 13, 25, 26, 52, 53, 81, 117)
    for i in range(231):
        seed = 37 * i - 2500
        n, m = sizes[i % len(sizes)], (11 * i) % 29
        data = instance(seed, n, m, horizons[i % len(horizons)])
        answers = direct(*data)
        pairs(answers, m)
        assert answers == trace(*data), (seed, n, m)

    # Only generate these horizons. Never send them to either literal loop.
    instance(0, 1, 0, 10**15)
    instance(-19, 78, 1, 10**15 - 1)
    nxt, cost, queries = instance(2**67 + 83, 3072, 113, 10**15)
    assert min(cost) < 0 < max(cost)
    assert len(set(nxt)) < len(nxt)
    assert len({x for x, _ in queries}) > 1
    assert len({steps for _, steps in queries}) > 1
    alternate = generate(84, len(nxt), len(queries), 10**15)
    assert all(left != right for left, right in zip((nxt, cost, queries), alternate))
    print("Verified hand example, 231 small batches and 3 large-horizon inputs")


if __name__ == "__main__":
    main()
