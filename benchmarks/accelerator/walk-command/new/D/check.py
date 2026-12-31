"""Local checks of the generator and the literal evaluator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -10**6 <= c <= 10**6 for c in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        state, steps = query
        assert type(state) is int and 0 <= state < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon


def reference(nxt, cost, queries):
    result = []
    for start, remaining in queries:
        visited = []
        while remaining:
            visited.append(start)
            start = nxt[start]
            remaining -= 1
        result.append((start, sum(cost[i] for i in visited)))
    return tuple(result)


def verify(data):
    answers = direct(*data)
    assert type(answers) is tuple
    for pair in answers:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
    assert answers == reference(*data)


def signature(data):
    nxt, cost, queries = data
    return nxt, cost, tuple(start for start, steps in queries)


def check_routes(nxt, cost):
    # Each regular turn has one filling credit. Diversions converge
    # before that circuit, even when a scan begins halfway along it.
    found_diversion = False
    for start in range(len(nxt)):
        path = []
        state = start
        while state not in path:
            path.append(state)
            state = nxt[state]
        split = path.index(state)
        found_diversion |= split > 0
        assert all(cost[i] > 0 for i in path[:split])
        circuit = path[split:]
        assert len(circuit) in (6, 8, 10, 12)
        assert sum(cost[i] < 0 for i in circuit) == 1
    assert found_diversion


def check():
    # From 3 the first two charges are 35 and 11. Each lap from 0
    # costs 6 - 40 + 11 = -23. From 2, five steps cost -23 + 11 + 6.
    example = (
        (1, 2, 0, 2),
        (6, -40, 11, 35),
        ((3, 0), (1, 1), (3, 2), (2, 5), (0, 3), (1, 1)),
    )
    assert direct(*example) == (
        (3, 0), (2, -40), (0, 46), (1, -6), (0, -23), (2, -40)
    )
    verify(example)
    verify(((0, 1), (-1_000_000, 1_000_000), ((0, 3), (1, 5), (1, 0))))

    cases = 0
    for seed in (-23, 0, 1, 7, 91, 2**65 + 27):
        for n in (1, 2, 5, 6, 7, 10, 11, 24, 37, 113):
            for m, horizon in ((0, 9), (1, 0), (9, 1), (16, 8), (23, 31)):
                data = generate(seed, n, m, horizon)
                schema(data, n, m, horizon)
                assert generate(seed, n, m, horizon) == data
                other = generate(seed, n, m, horizon + 7)
                schema(other, n, m, horizon + 7)
                assert signature(data) == signature(other)
                verify(data)
                cases += 1
    assert cases == 300

    # Never evaluate a long walk in this check.
    small = generate(31, 257, 373, 0)
    schema(small, 257, 373, 0)
    check_routes(small[0], small[1])
    for horizon in (10**15 - 1, 10**15):
        large = generate(31, 257, 373, horizon)
        schema(large, 257, 373, horizon)
        assert large == generate(31, 257, 373, horizon)
        assert signature(large) == signature(small)
        assert len({steps for _, steps in large[2]}) > 1

    different = generate(32, 257, 373, 0)
    assert all(a != b for a, b in zip(signature(small), signature(different)))


if __name__ == "__main__":
    check()
