"""Independent walking oracle and exact tests for very long forecasts."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        position = start
        total = 0
        while steps:
            total += cost[position]
            position = nxt[position]
            steps -= 1
        answers.append((position, total))
    return tuple(answers)


def verify(nxt, cost, queries, expected):
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for q, pair, answer in zip(queries, actual, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == answer, (q, pair, answer)
    assert len(expected) == len(queries)


def check_random():
    rng = Random(290837)
    for trial in range(512):
        n = rng.randrange(1, 39)
        mode = trial % 8
        labels = list(range(n))
        rng.shuffle(labels)
        if mode == 0:
            graph = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            graph = list(range(n))
        elif mode == 2:
            graph = list(range(1, n)) + [0]
        elif mode == 3:
            graph = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 4:
            graph = [rng.randrange((i // 5) * 5, min(n, (i // 5 + 1) * 5))
                     for i in range(n)]
        elif mode == 5:
            graph = [0] + [(i - 1) // 2 for i in range(1, n)]
        elif mode == 6:
            graph = [rng.randrange(i + 1) for i in range(n)]
        else:
            graph = [rng.randrange(min(n, 4)) for _ in range(n)]
        shuffled = [0] * n
        for i, target in enumerate(graph):
            shuffled[labels[i]] = labels[target]
        nxt = tuple(shuffled)
        cost = tuple(rng.choice((-1000000, 0, 1000000, rng.randint(-73, 73)))
                     for _ in range(n))
        batch = [(rng.randrange(n), rng.randrange(3 * n + 1))
                 for _ in range(rng.randrange(1, 17))]
        if trial % 31 == 0:
            batch = []
        elif trial % 17 == 0:
            batch = [(x, rng.randrange(6)) for x, _ in batch]
        else:
            batch.insert(0, (rng.randrange(n), 2 * n + 30))
            batch.extend([(labels[-1], 0), (labels[0], 1), batch[0]])
        queries = tuple(batch)
        verify(nxt, cost, queries, literal(nxt, cost, queries))


def check_huge():
    horizon = 10**15
    nxt = (0, 1, 2)
    cost = (-1000000, 1000000, 0)
    queries = ((1, horizon), (0, horizon), (2, horizon), (0, 0), (1, horizon))
    verify(nxt, cost, queries, ((1, 10**21), (0, -(10**21)), (2, 0), (0, 0),
                               (1, 10**21)))

    # One five-step lap gains a million. The other cycle balances exactly.
    nxt = (1, 2, 3, 4, 0, 6, 5)
    cost = (999999, -1000000, 7, -3, 999997, -500000, 500000)
    queries = ((0, horizon), (3, horizon - 1), (4, horizon - 2),
               (6, horizon - 1), (5, horizon), (4, 2), (0, horizon))
    score = 2 * 10**20
    verify(nxt, cost, queries, ((0, score), (2, score - 7), (2, score - 4),
                               (5, 500000), (5, 0), (1, 1999996), (0, score)))

    # Discover a 4096-state descent one new state per query. Then stop
    # at every possible depth across those joins, including exact exits.
    length = 4096
    nxt = (0,) + tuple(range(length))
    cost = tuple(17 * x - 50000 for x in range(length + 1))
    queries = tuple((x, horizon) for x in range(1, length + 1))
    queries += tuple((length, k) for k in range(length + 2))
    queries += ((length, horizon - 1), (1997, horizon), (0, horizon))
    expected = []
    for x, k in queries:
        used = min(x, k)
        index_sum = used * (2 * x - used + 1) // 2
        expected.append((x - used, 17 * index_sum - 50000 * k))
    verify(nxt, cost, queries, tuple(expected))


def check_crossings():
    # Long branches reach interior slots of earlier branches. The final
    # attachment to the root run is partway around the cycle.
    nxt = tuple(range(1, 17)) + (3,)
    starts = [0]
    for length, join in ((9, 14), (21, 20), (6, 29), (13, 46), (17, 54), (11, 19)):
        starts.append(len(nxt))
        nxt += tuple(range(len(nxt) + 1, len(nxt) + length)) + (join,)
    cost = tuple(i * i - 1731 for i in range(len(nxt)))
    queries = tuple((i, 311) for i in starts)
    queries += tuple((i, k) for i in starts for k in range(100))
    verify(nxt, cost, queries, literal(nxt, cost, queries))


def check_small_maps():
    # All 4^4 successor maps. The first request forces indexed exploration.
    cost = (-1000000, 1234, 1000000, -29)
    queries = tuple((x, k) for k in (37, 0, 1, 2, 6, 7, 8, 9) for x in (2, 0, 3, 1))
    for nxt in product(range(4), repeat=4):
        verify(nxt, cost, queries, literal(nxt, cost, queries))


def check_sparse():
    # Visit just a few states, hit the promotion threshold exactly at a
    # merge, and reach it inside a run while the older links remain live.
    n = 2048
    nxt = (1,) + tuple(range(96)) + tuple(range(97, n))
    cost = tuple(113 - i * i // 8 for i in range(n))
    for queries in (
        ((11, 1345), (20, 1344), (9, 44), (8, 1), (20, 6)),
        ((12, 1111), (10, 7), (18, 54), (31, 14), (37, 8), (88, 86)),
        ((20, 1400), (84, 59), (60, 6), (3, 2119), (84, 2311)),
    ):
        verify(nxt, cost, queries, literal(nxt, cost, queries))

    # One query ends before a long circuit has been explored.
    n = 16400
    nxt = tuple(range(1, n)) + (0,)
    cost = (17,) * n
    queries = ((n - 1, 2050),)
    verify(nxt, cost, queries, ((2049, 34850),))


if __name__ == "__main__":
    check_random()
    check_huge()
    check_crossings()
    check_small_maps()
    check_sparse()
