"""Check whole-party boarding, departure charges and replay boundaries."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _boardings, direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(items) is tuple for items in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(v) is int and -4 <= v <= 1 for v in cost)
    assert not queries or queries[0][1] == horizon
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        assert type(q[0]) is type(q[1]) is int
        assert 0 <= q[0] < n and horizon // 2 <= q[1] <= horizon


def replay(nxt, cost, queries):
    edges = tuple(zip(nxt, cost))
    results = []
    for node, left in queries:
        assert left <= 128
        charges = []
        while left:
            node, charge = edges[node]
            charges.append(charge)
            left -= 1
        results.append((node, sum(charges)))
    return tuple(results)


def hand_example():
    parties = (2, 3, 1, 4)
    # Six board from the opening cursor. The next cabin takes the
    # remaining party of four, returning to the opening state.
    nxt = (7, 7, 4, 5, 1, 3, 3, 0)
    cost = (1, -1, 0, 1, -3, -1, -4, -1)
    assert tuple(_boardings(parties, 6, 2, 1)) == tuple(zip(nxt, cost))
    queries = ((0, 0), (0, 1), (0, 2), (2, 3), (1, 4), (2, 3))
    assert direct(nxt, cost, queries) == ((0, 0), (7, 1), (0, 0), (7, -4), (0, -2), (7, -4))


def check_boardings():
    # Refill from scratch at every cursor, including wraps around short patterns.
    for count in range(1, 5):
        for parties in product(range(1, 5), repeat=count):
            for seats in (6, 8, 10):
                expected = []
                for phase, room in enumerate((seats, seats-2, seats)):
                    for cursor in range(count):
                        spare = room
                        while spare >= parties[cursor]:
                            spare -= parties[cursor]
                            cursor = (cursor + 1) % count
                        expected.append((((phase+1) % 3) * count + cursor, room-spare-seats+1))
                assert tuple(_boardings(parties, seats, 3, 1)) == tuple(expected)


def check():
    hand_example()
    check_boardings()
    sizes = (1, 2, 3, 4, 7, 17, 39, 71, 72, 73, 97, 128, 191, 257, 419, 640)
    horizons = (0, 1, 2, 3, 7, 14, 31, 48, 97, 128)
    for seed in range(-7, 7):
        for i, n in enumerate(sizes):
            m = (i + 3*seed) % 19
            horizon = horizons[(seed + i) % len(horizons)]
            data = generate(seed, n, m, horizon)
            schema(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            answers = direct(*data)
            assert type(answers) is tuple and answers == replay(*data)
            assert all(type(pair) is tuple and all(type(v) is int for v in pair)
                       for pair in answers)
            long = generate(seed, n, m, 10**15)
            schema(long, n, m, 10**15)
            assert data[:2] == long[:2]
            assert tuple(q[0] for q in data[2]) == tuple(q[0] for q in long[2])
    large = generate(31, 8192, 512, 10**15)
    schema(large, 8192, 512, 10**15)
    assert min(large[1]) < 0 < max(large[1])
    assert len(set(large[0])) < 8192
    assert large[:2] != generate(32, 8192, 0, 10**15)[:2]
    print("Passed 224 replays, boarding controls and horizon invariance")


if __name__ == "__main__":
    check()
