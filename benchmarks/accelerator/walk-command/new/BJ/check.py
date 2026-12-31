"""Check the billboard generator and a departure-by-departure reference."""

from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def pairs(values, length):
    assert type(values) is tuple and len(values) == length
    for pair in values:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and type(cost) is tuple
    assert len(nxt) == len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 and x % 10 == 0
               for x in cost)
    pairs(queries, m)
    assert all(0 <= x < n and horizon // 2 <= t <= horizon for x, t in queries)
    assert not m or queries[0][1] == horizon
    return nxt, cost, tuple(x for x, _ in queries)


def synchronized(nxt, cost, queries):
    # Move every active preview once per display interval.
    stops = [x for x, _ in queries]
    totals = [0] * len(queries)
    for tick in range(max((t for _, t in queries), default=0)):
        for i, (_, end) in enumerate(queries):
            if tick < end:
                prior = stops[i]
                stops[i] = nxt[prior]
                totals[i] += cost[prior]
    return tuple(zip(stops, totals))


def hand_check():
    # Entry 7 spends 900 then saves 600 before reaching 2. Each six-slot
    # rotation adds 600. Entry 8 shares the return path but saves 1200 first.
    nxt = (1, 2, 3, 4, 5, 0, 2, 6, 6)
    cost = (600, -300, 1200, -900, 300, -300, -600, 900, -1200)
    queries = ((7, 0), (7, 1), (7, 2), (7, 3), (7, 8), (8, 5), (2, 6),
               (7, 8), (4, 3), (1, 1))
    expected = ((7, 0), (6, 900), (2, 300), (3, 1500), (2, 900), (5, -1200),
                (2, 600), (2, 900), (1, 600), (2, -300))
    assert synchronized(nxt, cost, queries) == expected
    assert direct(nxt, cost, queries) == expected


def check_scripts():
    nxt, cost, queries = generate(81, 601, 73, 20)
    assert min(cost) < 0 < max(cost)
    assert len(set(nxt)) < len(nxt)
    assert len({x for x, _ in queries}) < len(queries)
    shapes = set()
    for start in range(len(nxt)):
        visited = {}
        x = start
        while x not in visited:
            visited[x] = len(visited)
            x = nxt[x]
        before = visited[x]
        rotation = len(visited) - before
        assert 0 <= before <= 4 * 90 and 1 <= rotation <= 36
        shapes.add((before, rotation))
    assert len({length for _, length in shapes}) > 1
    assert any(before for before, _ in shapes)
    other = generate(82, 601, 73, 20)
    assert nxt != other[0] and cost != other[1] and queries != other[2]


def check():
    hand_check()
    check_scripts()
    checked = 0
    for seed in (-10051, 0, 1, 42, 10**45 + 83):
        for n in (1, 2, 5, 6, 9, 17, 38, 97, 151):
            for m in (0, 1, 19):
                baseline = None
                for horizon in (0, 1, 2, 7, 23, 80, 10**15 - 1, 10**15):
                    data = generate(seed, n, m, horizon)
                    fixed = validate(data, n, m, horizon)
                    assert data == generate(seed, n, m, horizon)
                    if baseline is None:
                        baseline = fixed
                    assert fixed == baseline
                    if horizon <= 80:
                        answer = direct(*data)
                        pairs(answer, m)
                        assert answer == synchronized(*data)
                        checked += 1
    assert checked >= 180
    print("All checks passed")


if __name__ == "__main__":
    check()
