"""Check deterministic routes, horizon independence and exact departure costs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and type(cost) is tuple and type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(fee) is int and -10**6 <= fee <= 10**6 for fee in cost)
    for item in queries:
        assert type(item) is tuple and len(item) == 2
        start, ticks = item
        assert type(start) is int and 0 <= start < n
        assert type(ticks) is int and horizon // 2 <= ticks <= horizon
    assert not queries or queries[0][1] == horizon
    return nxt, cost, tuple(item[0] for item in queries)


def walk(data):
    nxt, cost, queries = data
    legs = tuple(zip(nxt, cost))
    replies = []
    for vertex, remaining in queries:
        charges = []
        while remaining:
            vertex, fee = legs[vertex]
            charges.append(fee)
            remaining -= 1
        replies.append((vertex, sum(charges)))
    return tuple(replies)


def hand_example():
    # From 4 the first three charges are 2, 6 and -14. State 2 is next.
    data = ((1, 2, 0, 1, 3), (10, -14, 8, 6, 2),
            ((4, 0), (3, 1), (4, 3), (1, 5), (4, 7), (2, 1), (4, 3)))
    expected = ((4, 0), (1, 6), (2, -6), (0, -2), (0, 6), (0, 8), (2, -6))
    assert direct(*data) == expected == walk(data)


def check():
    hand_example()
    counts = (0, 1, 7, 23)
    sizes = (1, 2, 6, 14, 25, 43, 85, 137, 211, 377)
    horizons = (0, 1, 2, 7, 32, 95)
    small = 0
    for s, seed in enumerate((-23, 0, 1, 1481, 2**65 + 9)):
        for i, n in enumerate(sizes):
            m = counts[(i + s) % len(counts)]
            fixed = None
            for h in horizons:
                data = generate(seed, n, m, h)
                identity = validate(data, n, m, h)
                if fixed is None:
                    fixed = identity
                assert identity == fixed
                out = direct(*data)
                assert type(out) is tuple and len(out) == m
                assert all(type(row) is tuple and len(row) == 2
                           and all(type(z) is int for z in row) for row in out)
                assert out == walk(data)
                assert data == generate(seed, n, m, h)
                small += 1
            large = generate(seed, n, m, 10**15)
            assert validate(large, n, m, 10**15) == fixed
            assert large == generate(seed, n, m, 10**15)
    assert small == 300

    horizon = 10**15
    first = generate(17, 997, 151, horizon)
    second = generate(28, 997, 151, horizon)
    for data in (first, second):
        nxt, cost, starts = validate(data, 997, 151, horizon)
        assert min(cost) < 0 < max(cost)
        assert len(set(nxt)) < len(nxt)
        assert len(set(starts)) > 1
        assert len({t for _, t in data[2]}) > 1
    assert first[0] != second[0] and first[1] != second[1] and first[2] != second[2]


if __name__ == "__main__":
    check()
