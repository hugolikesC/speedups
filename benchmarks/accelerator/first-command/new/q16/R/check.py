"""Small deterministic checks for the print queue application."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _job_ms, direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(part) is tuple for part in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(j) is int and 0 <= j < n for j in nxt)
    assert all(type(t) is int and 3400 <= t <= 668000 for t in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if queries:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(start for start, _ in queries)


def compare(data):
    nxt, cost, queries = data
    replies = direct(*data)
    assert type(replies) is tuple and len(replies) == len(queries)
    for answer, (start, count) in zip(replies, queries):
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(value) is int for value in answer)
        route = [start]
        while len(route) <= count:
            route.append(nxt[route[-1]])
        charged = sum(cost[job] for job in route[:-1])
        assert answer == (route[-1], charged)


def hand_worked():
    # Two rush tickets lead into the backlog. Tickets 1 and 2 repeat.
    nxt = (1, 2, 1, 0, 3, 5)
    stocks = (0, 0, 2, 1, 1, 3)
    sheets = (4, 6, 2, 5, 1, 10)
    cost = tuple(
        _job_ms(stocks[i], stocks[j], sheets[i], 1000)
        for i, j in enumerate(nxt)
    )
    assert cost == (7000, 61000, 30000, 32000, 4000, 18000)
    assert _job_ms(2, 3, 400, 1000) == 668000
    assert _job_ms(0, 0, 1, 400) == 3400
    # Starting at 4, jobs 4, 3, 0, 1, 2 charge 4+32+7+61+30 seconds.
    queries = ((4, 5), (2, 0), (0, 2), (1, 3), (5, 2), (3, 1), (4, 5))
    expected = (
        (1, 134000), (2, 0), (2, 68000), (2, 152000),
        (5, 36000), (0, 32000), (1, 134000),
    )
    assert direct(nxt, cost, queries) == expected
    compare((nxt, cost, queries))


def main():
    hand_worked()
    for seed in (-7, 0, 1, 41, 103, 2**70 + 39):
        for n in (1, 2, 5, 14, 24, 63, 139, 257):
            m = 6 + (n + seed) % 12
            signature = None
            for horizon in (0, 1, 4, 17, 63, 10**15):
                data = generate(seed, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                current = validate(data, n, m, horizon)
                if signature is None:
                    signature = current
                assert current == signature
                if horizon < 10**15:
                    compare(data)
            for m_short in (0, 1):
                small = generate(seed, n, m_short, 5)
                assert validate(small, n, m_short, 5) == (
                    signature[0], signature[1], signature[2][:m_short]
                )
                compare(small)

    first = validate(generate(19, 257, 37, 10), 257, 37, 10)
    second = validate(generate(20, 257, 37, 10), 257, 37, 10)
    assert all(left != right for left, right in zip(first, second))
    # Distinct presses have separate rotations and some saved tickets merge.
    nxt, cost, _ = first
    assert len(set(cost)) > 1 and len(set(nxt)) < len(nxt)
    seen = set()
    rotations = 0
    for ticket in range(len(nxt)):
        path = set()
        while ticket not in seen:
            seen.add(ticket)
            path.add(ticket)
            ticket = nxt[ticket]
        if ticket in path:
            rotations += 1
    assert rotations >= 2


if __name__ == "__main__":
    main()
