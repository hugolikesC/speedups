"""Verify appointment walks, route invariance and ordered answers."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def trace(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        route = [start]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        answers.append((route[-1], sum(cost[visit] for visit in route[:-1])))
    return tuple(answers)


def check_generation(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    assert type(data) is tuple and len(data) == 3
    assert data == generate(seed, n, m, horizon)
    nxt, cost, queries = data
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon
    next_again, costs_again, other = generate(seed, n, m, 0 if horizon else 23)
    assert nxt == next_again and cost == costs_again
    assert tuple(q[0] for q in queries) == tuple(q[0] for q in other)
    return data


def check_small(seed, n, m, horizon):
    data = check_generation(seed, n, m, horizon)
    got = direct(*data)
    assert type(got) is tuple and len(got) == m
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
    assert got == trace(*data), (seed, n, m, horizon)


def hand_worked():
    # Visits 4 and 3 lead to the circuit 1, 2, 0. The backlog costs
    # -5 + 7 = 2 minutes and a full circuit costs -3 + 2 + 4 = 3.
    nxt = (1, 2, 0, 1, 3, 5)
    cost = (4, -3, 2, 7, -5, -2)
    queries = ((0, 0), (0, 1), (1, 3), (4, 2), (4, 5), (5, 4), (4, 2), (0, 7))
    expected = ((0, 0), (1, 4), (1, 3), (1, 2), (1, 5), (5, -8), (1, 2), (1, 10))
    assert direct(nxt, cost, queries) == trace(nxt, cost, queries) == expected
    assert direct(nxt, cost, ()) == ()


def main():
    hand_worked()
    sizes = (1, 2, 4, 7, 13, 31, 64, 117, 235)
    batches = (0, 1, 2, 5, 17, 33, 64)
    horizons = (0, 1, 2, 5, 14, 29, 60, 75)
    for i in range(288):
        check_small(i - 144, sizes[i % len(sizes)], batches[i % len(batches)],
                    horizons[i % len(horizons)])

    # Generation only. Neither loop evaluator sees a long forecast.
    check_generation(17, 1, 0, 10**15)
    check_generation(-81, 19, 31, 10**15 - 1)
    nxt, cost, queries = check_generation(37, 521, 93, 10**15)
    assert min(cost) < 0 < max(cost)
    assert len({start for start, _ in queries}) > 1
    assert len({steps for _, steps in queries}) > 1
    incoming = [0] * len(nxt)
    for v in nxt:
        incoming[v] += 1
    assert min(incoming) == 0 and max(incoming) > 1
    other = generate(38, 521, 93, 10**15)
    assert other[0] != nxt and other[1] != cost and other[2] != queries


if __name__ == "__main__":
    main()
