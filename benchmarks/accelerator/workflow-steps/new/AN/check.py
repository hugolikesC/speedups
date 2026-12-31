"""Validate intermission previews with independent playback traces."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def trace(nxt, cost, queries):
    output = []
    for start, count in queries:
        played = []
        cursor = start
        while len(played) < count:
            played.append(cursor)
            cursor = nxt[cursor]
        output.append((cursor, sum(cost[i] for i in played)))
    return tuple(output)


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(table) is tuple for table in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and 3600 <= x <= 15550 and x % 50 == 0 for x in cost)
    for i, pair in enumerate(queries):
        assert type(pair) is tuple and len(pair) == 2
        card, count = pair
        assert type(card) is int and 0 <= card < n
        assert type(count) is int and horizon // 2 <= count <= horizon
        if i == 0:
            assert count == horizon


def starts(data):
    return tuple(card for card, _ in data[2])


def hand_check():
    # Local cards 4 and 5 both lead through 3 and 2 to the 0,1 loop.
    # Card 4 adds 4800 ms to the common 8400 + 10000 ms introduction.
    nxt = (1, 0, 0, 2, 3, 3)
    cost = (6400, 7200, 10000, 8400, 4800, 6000)
    queries = ((4, 3), (5, 3), (2, 4), (1, 2), (3, 0), (5, 1), (4, 3))
    wanted = ((0, 23200), (0, 24400), (1, 30000), (1, 13600),
              (3, 0), (3, 6000), (0, 23200))
    assert direct(nxt, cost, queries) == trace(nxt, cost, queries) == wanted


def small():
    for seed in range(-4, 21):
        for n in (1, 2, 4, 7, 12, 27, 56, 98, 157, 421):
            m = (3 * n + 7 * seed) % 24
            horizon = (11 * seed + 5 * n) % 41
            data = generate(seed, n, m, horizon)
            schema(data, n, m, horizon)
            assert generate(seed, n, m, horizon) == data
            changed = generate(seed, n, m, 43 - horizon)
            schema(changed, n, m, 43 - horizon)
            assert changed[:2] == data[:2] and starts(changed) == starts(data)
            got = direct(*data)
            assert type(got) is tuple and len(got) == m
            for result in got:
                assert type(result) is tuple and len(result) == 2
                assert all(type(value) is int for value in result)
            assert got == trace(*data), (seed, n, m, horizon)


def generation_only():
    n, m, horizon = 4096, 385, 10**15
    data = generate(193, n, m, horizon)
    schema(data, n, m, horizon)
    assert data == generate(193, n, m, horizon)
    zero = generate(193, n, m, 0)
    schema(zero, n, m, 0)
    assert zero[:2] == data[:2] and starts(zero) == starts(data)
    other = generate(194, n, m, horizon)
    assert data[0] != other[0] and data[1] != other[1]
    assert starts(data) != starts(other)
    assert len(set(starts(data))) > 100
    assert len({length for _, length in data[2]}) > 100
    incoming = [0] * n
    for target in data[0]:
        incoming[target] += 1
    assert incoming.count(0) > 10 and max(incoming) >= 3


if __name__ == "__main__":
    hand_check()
    small()
    generation_only()
