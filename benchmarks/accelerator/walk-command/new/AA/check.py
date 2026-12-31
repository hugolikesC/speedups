"""Small independent checks of lighting playback requests."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        x, steps = q
        assert type(x) is int and 0 <= x < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert m == 0 or queries[0][1] == horizon


def reference(nxt, cost, queries):
    expected = []
    for x, steps in queries:
        route = [x]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        expected.append((route[-1], sum(cost[v] for v in route[:-1])))
    return tuple(expected)


def check_small():
    cases = 0
    for seed in (-71, 0, 1, 152, 2**62 + 19):
        for n in (1, 2, 7, 16, 39, 97, 201, 374):
            for horizon in (0, 1, 2, 11, 80, 275):
                m = (cases * 7) % 19
                data = generate(seed, n, m, horizon)
                schema(data, n, m, horizon)
                assert generate(seed, n, m, horizon) == data
                other = generate(seed, n, m, 2 * horizon + 1)
                schema(other, n, m, 2 * horizon + 1)
                assert other[:2] == data[:2]
                assert tuple(q[0] for q in other[2]) == tuple(q[0] for q in data[2])
                result = direct(*data)
                assert type(result) is tuple and len(result) == m
                for pair in result:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(field) is int for field in pair)
                assert result == reference(*data)
                cases += 1
    assert cases == 240


def check_long_inputs():
    for seed, n, m in ((3, 1, 5), (-1, 71, 0), (999, 422, 47)):
        data = generate(seed, n, m, 10**15)
        schema(data, n, m, 10**15)
        assert data == generate(seed, n, m, 10**15)
        short = generate(seed, n, m, 0)
        assert data[:2] == short[:2]
        assert tuple(q[0] for q in data[2]) == tuple(q[0] for q in short[2])


def check_hand_example():
    # The loop through 1, 2, 3 adds 20 watt-seconds to either approach.
    nxt = (1, 2, 3, 1, 2, 5)
    cost = (120, -30, 60, -10, -90, -25)
    queries = ((0, 0), (0, 1), (0, 5), (0, 4), (4, 4), (5, 6), (2, 3), (0, 4))
    expected = ((0, 0), (1, 120), (2, 110), (1, 140), (2, -70), (5, -150), (2, 20), (1, 140))
    assert direct(nxt, cost, queries) == expected
    assert direct(nxt, cost, ()) == ()


if __name__ == "__main__":
    check_hand_example()
    check_small()
    check_long_inputs()
    left = generate(1, 372, 24, 12)
    right = generate(2, 372, 24, 12)
    assert all(a != b for a, b in zip(left, right))
    assert min(left[1]) < 0 < max(left[1])
