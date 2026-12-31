"""Small deterministic checks for the rail pool forecasts."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def check_input(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        x, steps = pair
        assert type(x) is int and 0 <= x < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert m == 0 or queries[0][1] == horizon
    return nxt, cost, tuple(x for x, _ in queries)


def literal(nxt, cost, queries):
    # Build each short trajectory and invoice its departure sequence separately.
    answers = []
    for start, steps in queries:
        assert steps <= 100
        route = [start]
        for _ in range(steps):
            route.append(nxt[route[-1]])
        answers.append((route[-1], sum(cost[v] for v in route[:-1])))
    return tuple(answers)


def hand_worked():
    # The circuit costs 6000 cents. Paths from 5 and 6 both join at 4,
    # reaching 0 with balances of 5000 and 12000 cents respectively.
    nxt = (1, 2, 3, 0, 0, 4, 4)
    cost = (-15000, 18000, -8000, 11000, 7000, -2000, 5000)
    queries = ((5, 0), (5, 1), (5, 2), (5, 3), (5, 7), (6, 6), (1, 3), (5, 2))
    expected = ((5, 0), (4, -2000), (0, 5000), (1, -10000),
                (1, -4000), (0, 18000), (0, 21000), (0, 5000))
    assert direct(nxt, cost, queries) == expected == literal(nxt, cost, queries)
    assert direct((0,), (-5000,), ((0, 3), (0, 0))) == ((0, -15000), (0, 0))


def check():
    hand_worked()
    count = 0
    for a, seed in enumerate((-79, 0, 1, 384, 2**70 + 223)):
        for b, n in enumerate((1, 2, 3, 4, 9, 19, 53, 99, 187, 257)):
            m = (5 * a + 7 * b) % 23
            stable = None
            for horizon in (0, 1, 2, 7, 24, 65):
                data = generate(seed, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                current = check_input(data, n, m, horizon)
                assert stable is None or current == stable
                stable = current
                actual = direct(*data)
                assert type(actual) is tuple and len(actual) == m
                for pair in actual:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(v) is int for v in pair)
                assert actual == literal(*data)
                count += 1

    # No reference or direct execution on large horizons.
    for n, m in ((1, 5), (131, 0), (1003, 211)):
        short = check_input(generate(821, n, m, 0), n, m, 0)
        for horizon in (10**15 - 1, 10**15):
            data = generate(821, n, m, horizon)
            assert check_input(data, n, m, horizon) == short
            assert data == generate(821, n, m, horizon)
    nxt, cost, queries = generate(821, 1003, 211, 32)
    assert min(cost) < 0 < max(cost) and len(set(nxt)) < len(nxt)
    assert len({x for x, _ in queries}) > 1 and len({t for _, t in queries}) > 1
    other = generate(822, 1003, 211, 32)
    assert all(a != b for a, b in zip((nxt, cost, queries), other))
    assert count >= 180
    print(count, "small cases passed, including horizon invariance")


if __name__ == "__main__":
    check()
