"""Structural checks and a separate route-based reference for short runs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_pairs(values, n, m):
    assert type(values) is tuple and len(values) == m
    for pair in values:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and 0 <= pair[0] < n
        assert type(pair[1]) is int


def job(seed, n, m, horizon):
    inputs = generate(seed, n, m, horizon)
    assert type(inputs) is tuple and inputs == generate(seed, n, m, horizon)
    nxt, cost, queries = inputs
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and abs(c) <= 10**6 for c in cost)
    check_pairs(queries, n, m)
    assert not m or queries[0][1] == horizon
    assert all(horizon // 2 <= t <= horizon for _, t in queries)
    other = generate(seed, n, m, 0 if horizon else 61)
    assert inputs[:2] == other[:2]
    assert tuple(x for x, _ in queries) == tuple(x for x, _ in other[2])
    return inputs


def trace(nxt, cost, queries):
    result = []
    for x, count in queries:
        visited = [x]
        while count:
            visited.append(nxt[visited[-1]])
            count -= 1
        result.append((visited[-1], sum(cost[v] for v in visited[:-1])))
    return tuple(result)


def hand():
    # A two-phase rim draws 0 then 180 mJ. Screen level one adds 120 mJ.
    # At a 180 mJ allowance the alternating states 0 and 3 save 60 per lap.
    nxt = (3, 3, 0, 0)
    cost = (-180, -60, 0, 120)
    queries = ((0, 0), (1, 1), (1, 2), (2, 3), (3, 4), (0, 5), (1, 2))
    expected = ((0, 0), (3, -60), (0, 60), (0, -60), (3, -120), (3, -300), (0, 60))
    assert direct(nxt, cost, queries) == expected == trace(nxt, cost, queries)


def main():
    hand()
    sizes = (1, 2, 5, 8, 15, 16, 30, 64, 122, 251, 509)
    lengths = (0, 1, 2, 7, 26, 47, 103)
    for i in range(264):
        n = sizes[i % len(sizes)]
        m = (0, 1, 5, 12, 31)[i % 5]
        h = lengths[i % len(lengths)]
        inputs = job(3*i - 109, n, m, h)
        answers = direct(*inputs)
        check_pairs(answers, n, m)
        assert answers == trace(*inputs), i

    # Large horizons are used solely to generate and inspect inputs.
    for seed in (0, -59, 72, 1024):
        job(seed, 1, 3, 10**15)
        job(seed, 18, 0, 10**15)
        nxt, cost, queries = job(seed, 2101, 360, 10**15)
        assert min(cost) < 0 < max(cost)
        assert len(set(nxt)) < len(nxt)
        assert len({x for x, _ in queries}) > 1
        assert len({t for _, t in queries}) > 1
    first = generate(13, 847, 200, 10**15 - 1)
    second = generate(14, 847, 200, 10**15 - 1)
    assert all(a != b for a, b in zip(first, second))


if __name__ == "__main__":
    main()
