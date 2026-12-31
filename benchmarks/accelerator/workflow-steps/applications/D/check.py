"""Check rail circulation, route costs and reproducible request generation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(t) is int and 0 <= t < n for t in nxt)
    assert all(type(c) is int and abs(c) <= 1_000_000 for c in cost)
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        start, steps = q
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon
    return tuple(start for start, _ in queries)


def routes(nxt, cost):
    if len(nxt) == 1:
        assert nxt == (0,) and cost[0] < 0
        return
    base = 0
    while base < len(nxt):
        # Loaded moves earn a positive margin. Empty movements incur costs.
        turn = base
        while turn < len(nxt) and cost[turn] > 0:
            turn += 1
        end = turn + (turn - base)
        assert base < turn and end <= len(nxt)
        assert all(nxt[i] == i + 1 for i in range(base, end - 1))
        assert nxt[end - 1] == base
        assert all(c < 0 for c in cost[turn:end])
        # Longer legs earn more outbound and cost more on the way back.
        legs = range(turn - base)
        assert sorted(legs, key=lambda j: cost[base + j]) == sorted(
            legs, key=lambda j: -cost[end - 1 - j])
        yard = base
        base = end
        while base < len(nxt) and cost[base] < 0:
            assert nxt[base] == yard or turn <= nxt[base] < base
            base += 1


def listed_path(nxt, cost, query):
    start, steps = query
    path = [start]
    for _ in range(steps):
        path.append(nxt[path[-1]])
    return path[-1], sum(cost[node] for node in path[:-1])


def hand_example():
    # Loaded 45 km and 90 km, then empty over the same track.
    # State 4 is a 30 km shop return joining the last empty leg.
    nxt = (1, 2, 3, 0, 3)
    cost = (5000, 10400, -5800, -3100, -2200)
    queries = ((4, 4), (0, 4), (2, 0), (3, 1), (4, 4))
    assert direct(nxt, cost, queries) == (
        (2, 10100), (0, 6500), (2, 0), (0, -3100), (2, 10100))


def main():
    hand_example()
    for i in range(240):
        seed, n, m, h = i - 119, 1 + (17 * i) % 80, (7 * i) % 32, (13 * i) % 37
        data = generate(seed, n, m, h)
        starts = schema(data, n, m, h)
        assert data == generate(seed, n, m, h)
        other = generate(seed, n, m, h + 43)
        assert data[:2] == other[:2]
        assert starts == schema(other, n, m, h + 43)
        nxt, cost, queries = data
        routes(nxt, cost)
        result = direct(*data)
        assert type(result) is tuple
        assert all(type(pair) is tuple and len(pair) == 2 and
                   all(type(x) is int for x in pair) for pair in result)
        assert result == tuple(listed_path(nxt, cost, q) for q in queries)

    # Generate large step counts without running any of those walks.
    n, m, h = 4097, 1024, 10**15
    large = generate(47, n, m, h)
    starts = schema(large, n, m, h)
    routes(*large[:2])
    assert large == generate(47, n, m, h)
    short = generate(47, n, m, 0)
    assert large[:2] == short[:2] and starts == schema(short, n, m, 0)
    assert len(set(starts)) > 1 and len({k for _, k in large[2]}) > 1
    changed = generate(48, n, m, h)
    assert all(a != b for a, b in zip(large, changed))
    print("Passed hand calculation, 240 small cases and large-horizon generation.")


if __name__ == "__main__":
    main()
