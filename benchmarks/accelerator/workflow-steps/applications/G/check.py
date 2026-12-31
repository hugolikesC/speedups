"""Verify cinema display routes and their signed timing differences."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(seq) is tuple for seq in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(c) is int and -6000 <= c <= 10480 and c % 40 == 0 for c in cost)
    if m:
        assert queries[0][1] == horizon
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        start, steps = q
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon


def planned(nxt, cost, queries):
    # Reconstruct elapsed wall time from a list of visited cards, then
    # subtract the nominal duration of the entire request at the end.
    answers = []
    for start, steps in queries:
        route = [start]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        elapsed = sum(10000 + cost[v] for v in route[:-1])
        answers.append((route[-1], elapsed - 10000 * steps))
    return tuple(answers)


def verify_answers(data):
    actual = direct(*data)
    assert type(actual) is tuple and len(actual) == len(data[2])
    for answer in actual:
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(value) is int for value in answer)
    assert actual == planned(*data)


def hand_worked():
    # Entrances 4 and 5 lead to sponsor 3 and the loop 0, 1, 2.
    # From 4, five plays take 5 + 9 + 12 + 8 + 15 = 49 seconds.
    # Another lap takes 35 seconds, making eight plays four seconds late.
    data = ((1, 2, 0, 0, 3, 3),
            (2000, -2000, 5000, -1000, -5000, -3000),
            ((4, 5), (5, 2), (1, 3), (3, 0), (4, 8), (4, 5)))
    assert direct(*data) == ((0, -1000), (0, -4000), (1, 5000),
                             (3, 0), (0, 4000), (0, -1000))
    verify_answers(data)


def same_routes(left, right):
    assert left[:2] == right[:2]
    assert tuple(q[0] for q in left[2]) == tuple(q[0] for q in right[2])


def main():
    hand_worked()
    horizons = (0, 1, 2, 7, 12, 27, 48, 81, 135)
    for i in range(240):
        seed = i * 9551 - 50000
        n = 1 + (i * 47) % 137
        m = (i * 17) % 29
        h = horizons[i % len(horizons)]
        data = generate(seed, n, m, h)
        schema(data, n, m, h)
        assert data == generate(seed, n, m, h)
        verify_answers(data)
        other = generate(seed, n, m, 2*h + 5)
        schema(other, n, m, 2*h + 5)
        same_routes(data, other)
    for n in (1, 2, 3):
        data = generate(-1, n, 11, 37)
        schema(data, n, 11, 37)
        verify_answers(data)

    # With very long horizons only inspect generation and invariance.
    large = generate(791, 4096, 1024, 10**15)
    schema(large, 4096, 1024, 10**15)
    same_routes(large, generate(791, 4096, 1024, 0))
    nxt, cost, queries = large
    assert min(cost) < 0 < max(cost)
    assert len(set(nxt)) < len(nxt)
    assert len({steps for _, steps in queries}) > 1
    assert len({start for start, _ in queries}) > 1
    assert generate(792, 4096, 0, 0)[:2] != large[:2]
    print("OK, 243 small schedules, hand-worked routes and large-horizon generation")


if __name__ == "__main__":
    main()
