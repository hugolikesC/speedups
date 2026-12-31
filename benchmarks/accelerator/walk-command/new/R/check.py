"""Small independent checks for the municipal collection forecast."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(inputs, n, m, horizon):
    assert type(inputs) is tuple
    nxt, cost, queries = inputs
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1_000_000 <= c <= 1_000_000 for c in cost)
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        x, t = q
        assert type(x) is int and 0 <= x < n
        assert type(t) is int and horizon // 2 <= t <= horizon
    if m:
        assert queries[0][1] == horizon


def reference(nxt, cost, queries):
    answers = []
    for start, length in queries:
        path = [start]
        while len(path) <= length:
            path.append(nxt[path[-1]])
        final = path.pop()
        answers.append((final, sum(cost[stop] for stop in path)))
    return tuple(answers)


def check_hand():
    # The ordinary round 0, 1, 2 costs 623 seconds over budget.
    # The two recovery lanes merge at 4. From 3, four departures
    # cost 9 - 5 + 15 + 620 = 639 and leave stop 0 next.
    nxt = (1, 2, 0, 4, 1, 4)
    cost = (-12, 15, 620, 9, -5, -20)
    queries = ((3, 4), (5, 1), (0, 6), (3, 0), (5, 5), (3, 2), (3, 4))
    expected = ((0, 639), (4, -20), (0, 1246), (3, 0), (1, 598), (1, 4), (0, 639))
    assert direct(nxt, cost, queries) == expected == reference(nxt, cost, queries)
    assert direct((0,), (-7,), ((0, 4), (0, 0))) == ((0, -28), (0, 0))
    assert direct((0,), (-7,), ()) == ()


def check_small():
    horizons = (0, 1, 2, 3, 7, 21, 96, 211, 419)
    for i, n in enumerate((1, 2, 3, 4, 8, 13, 25, 48, 79, 91, 158, 243)):
        for j in range(20):
            seed = j - 8
            m = (i * 7 + j * 11) % 25
            horizon = horizons[(i + j) % len(horizons)]
            inputs = generate(seed, n, m, horizon)
            validate(inputs, n, m, horizon)
            assert inputs == generate(seed, n, m, horizon)
            nxt, cost, queries = inputs
            other = generate(seed, n, m, horizon + 97)
            validate(other, n, m, horizon + 97)
            assert other[:2] == (nxt, cost)
            assert [q[0] for q in queries] == [q[0] for q in other[2]]
            results = direct(*inputs)
            assert type(results) is tuple and len(results) == m
            for pair in results:
                assert type(pair) is tuple and len(pair) == 2
                assert type(pair[0]) is type(pair[1]) is int
            assert results == reference(*inputs), (seed, n, m, horizon)


def check_long_horizon():
    n, m = 1451, 255
    high = generate(83, n, m, 10**15)
    validate(high, n, m, 10**15)
    assert high == generate(83, n, m, 10**15)
    nxt, cost, queries = high
    short = generate(83, n, m, 0)
    validate(short, n, m, 0)
    assert short[:2] == (nxt, cost)
    assert [x for x, _ in queries] == [x for x, _ in short[2]]
    other = generate(84, n, m, 10**15)
    assert all(a != b for a, b in zip(high, other))
    assert min(cost) < 0 < max(cost)
    assert len(set(nxt)) < n
    assert len({x for x, _ in queries}) > 1
    assert len({t for _, t in queries}) > 1


if __name__ == "__main__":
    check_hand()
    check_small()
    check_long_horizon()
