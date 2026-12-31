"""Check the preview archive, request schedule and literal replies."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and type(cost) is tuple and type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, length = query
        assert type(start) is int and 0 <= start < n
        assert type(length) is int and horizon // 2 <= length <= horizon
    if m:
        assert queries[0][1] == horizon


def replay(nxt, cost, queries):
    # First collect the played cards, then total their data differences.
    result = []
    for card, length in queries:
        played = []
        while len(played) < length:
            played.append(card)
            card = nxt[card]
        result.append((card, sum(cost[p] for p in played)))
    return tuple(result)


def duration_invariance(a, b):
    assert a[0] == b[0] and a[1] == b[1]
    assert tuple(card for card, _ in a[2]) == tuple(card for card, _ in b[2])


def hand_worked():
    # Featured cards 0, 1 and 2 cost 300 KiB per lap. Both offshoots
    # feed card 4. Playing 3 and 4 costs 250 - 80 and leaves card 1 next.
    nxt = (1, 2, 0, 4, 1, 4, 6)
    cost = (360, -120, 60, 250, -80, -30, 45)
    queries = ((0, 0), (0, 3), (1, 4), (3, 2), (3, 5), (5, 4), (6, 7), (3, 2), (2, 1))
    expected = ((0, 0), (0, 300), (2, 180), (1, 170), (1, 470),
                (0, -170), (6, 315), (1, 170), (0, 60))
    assert direct(nxt, cost, queries) == expected == replay(nxt, cost, queries)


def main():
    hand_worked()
    sizes = (1, 2, 3, 4, 5, 7, 9, 13, 18, 23, 24, 25, 39, 40, 41, 62, 95, 135, 233, 409)
    counts = (0, 1, 2, 3, 6, 9, 13, 17, 22, 27, 41)
    horizons = (0, 1, 2, 3, 5, 8, 9, 11, 17, 24, 35, 48, 79)
    seeds = (-2**47, -7001, -19, -1, 0, 1, 2, 3, 7, 29, 140, 515, 701, 50003, 2**53 + 9)
    for i, seed in enumerate(seeds):
        for j, n in enumerate(sizes):
            m = counts[(i + 2 * j) % len(counts)]
            h = horizons[(3 * i + j) % len(horizons)]
            data = generate(seed, n, m, h)
            schema(data, n, m, h)
            assert data == generate(seed, n, m, h)
            different = 0 if h else 47
            other = generate(seed, n, m, different)
            schema(other, n, m, different)
            duration_invariance(data, other)
            answers = direct(*data)
            assert type(answers) is tuple and len(answers) == m
            for pair in answers:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(v) is int for v in pair)
            assert answers == replay(*data), (seed, n, m, h)

    a = generate(27, 175, 65, 33)
    b = generate(28, 175, 65, 33)
    assert all(x != y for x, y in zip(a, b))

    # Long horizons exercise generation only.
    for n, m, h in ((1, 0, 10**15), (1, 11, 10**15 - 1), (1250, 504, 10**15)):
        data = generate(1539, n, m, h)
        schema(data, n, m, h)
        assert data == generate(1539, n, m, h)
        duration_invariance(data, generate(1539, n, m, 1))
        if n > 1:
            nxt, cost, queries = data
            assert len(set(nxt)) < n
            assert min(cost) < 0 < max(cost)
            assert len(set(queries)) < m
            assert len({x for x, _ in queries}) > 40
            assert len({k for _, k in queries}) > 10


if __name__ == "__main__":
    main()
