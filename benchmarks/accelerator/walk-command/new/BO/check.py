"""Small deterministic checks for the elevator display catalogue."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(batch, n, m, horizon):
    assert type(batch) is tuple and len(batch) == 3
    nxt, cost, queries = batch
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(c) is int and -1_000_000 <= c <= 1_000_000 for c in cost)
    assert all(c % 40_000 == 0 for c in cost)
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        start, steps = q
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(q[0] for q in queries)


def trace(nxt, cost, query):
    x, remaining = query
    visited = []
    while remaining:
        visited.append(x)
        x = nxt[x]
        remaining -= 1
    return x, sum(cost[source] for source in visited)


def compare(batch):
    nxt, cost, queries = batch
    actual = direct(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
    assert actual == tuple(trace(nxt, cost, query) for query in queries)


def hand_worked():
    # Two boarding floors share the last moving cue. From state zero
    # the three departures contribute 400000 - 200000 + 40000.
    nxt = (1, 3, 3, 4, 4)
    cost = (400_000, -200_000, 240_000, 40_000, 120_000)
    queries = ((0, 0), (0, 2), (1, 1), (2, 2), (0, 3), (0, 5), (0, 2))
    expected = (
        (0, 0), (3, 200_000), (3, -200_000), (4, 280_000),
        (4, 240_000), (4, 480_000), (3, 200_000),
    )
    assert direct(nxt, cost, queries) == expected
    compare((nxt, cost, queries))


def main():
    hand_worked()
    cases = 0
    for seed in (0, 1, -17, 2451, 2**75 + 97):
        for n in (1, 2, 3, 4, 5, 6, 7, 9, 13, 16, 27, 46, 81, 162, 193):
            m = 1 + (n + seed) % 13
            huge = 10**15
            baseline = generate(seed, n, m, huge)
            fixed = validate(baseline, n, m, huge)
            assert baseline == generate(seed, n, m, huge)
            empty = generate(seed, n, 0, 9)
            assert validate(empty, n, 0, 9)[:2] == fixed[:2]
            compare(empty)
            for horizon in (0, 1, 2, 7, 28, 97):
                batch = generate(seed, n, m, horizon)
                assert validate(batch, n, m, horizon) == fixed
                assert batch == generate(seed, n, m, horizon)
                compare(batch)
                cases += 1

    # Check for both motion directions, merged trips, short directory
    # loops and longer replay rides in a small collection of presets.
    first = generate(19, 701, 47, 11)
    other = generate(77, 701, 47, 11)
    assert all(a != b for a, b in zip(first, other))
    nxt, cost, queries = first
    assert min(cost) < 0 < max(cost)
    assert any(nxt[i] == i - 2 and nxt[i - 2] == i - 4 for i in range(4, len(nxt)))
    assert any(v == i + 2 for i, v in enumerate(nxt))
    assert any(v == i for i, v in enumerate(nxt))
    assert any(v < i - 7 for i, v in enumerate(nxt))
    incoming = [0] * len(nxt)
    for v in nxt:
        incoming[v] += 1
    assert max(incoming) >= 2
    assert min(q[1] for q in queries) < max(q[1] for q in queries)
    compare(first)
    assert cases >= 180
    print(f"Passed {cases} small batches plus hand, empty, diversity and horizon checks")


if __name__ == "__main__":
    main()
