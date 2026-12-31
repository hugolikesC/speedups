"""Independent literal comparisons and exact long-horizon walk identities."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


HORIZON = 10**15


def literal(nxt, cost, queries):
    rows = []
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        rows.append((state, total))
    return tuple(rows)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for request, got, want in zip(queries, actual, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is int and type(got[1]) is int
        assert got == want, (request, got, want, len(nxt))


def small():
    rng = Random(987004)
    for trial in range(540):
        n = rng.randrange(1, 48)
        order = list(range(n))
        rng.shuffle(order)
        mode = trial % 6
        if mode == 0:
            edges = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            edges = order.copy()  # A permutation with no noncyclic tail.
        elif mode == 2:
            edges = [rng.randrange(i + 1) for i in range(n)]
        elif mode == 3:
            edges = [max(0, i - 1) for i in range(n)]
            edges[0] = rng.randrange(n)
        elif mode == 4:
            edges = [rng.choice(order[:3]) for _ in range(n)]
        else:
            edges = [i if i % 4 == 0 else i - 1 for i in range(n)]
        nxt = tuple(edges)
        cost = tuple(rng.choice((-1000000, 1000000, 0, rng.randrange(-15, 16)))
                     for _ in range(n))
        queries = tuple((s, rng.randrange(4 * n + 1)) for s in order)
        queries += ((0, 0), (0, 1), (n - 1, 2), (n - 1, n), queries[0], queries[0])
        verify(nxt, cost, queries)
        verify(nxt, cost, queries[:1])
        if trial < 12:
            verify(nxt, cost, ())

    # Multiple branches share part of a tail. Discover parents before children.
    nxt = (0,) + tuple((i - 1) // 2 for i in range(1, 320))
    cost = tuple(9 - i for i in range(320))
    qs = tuple((i, 13) for i in range(320))
    qs += tuple((i, k) for i in range(319, 127, -1) for k in (5, 6, 7, 5))
    verify(nxt, cost, qs)

    # Sparse requests with a horizon shorter than the graph.
    nxt = tuple(range(1, 201)) + (157,)
    verify(nxt, tuple(range(201)), ((0, 100), (177, 89)))


def entry_phase():
    # For each possible cycle entry, make several branches share a tail.
    # A query can pass the virtual origin while still on the physical tail.
    for phase in range(11):
        ring = tuple(range(1, 11)) + (0,)
        tail = tuple(range(12, 21)) + (phase,)
        branches = (15, 21, 22, 23, 18, 25, 26, 27, 22, 29, 30, 31)
        nxt = ring + tail + branches
        cost = tuple(i * 3 - 19 for i in range(len(nxt)))
        discover = ((0, 25), (11, 19)) + tuple((i, 23) for i in range(21, 33))
        probes = tuple((i, k) for i in (21, 24, 28, 32) for k in range(27))
        verify(nxt, cost, discover + probes)

        # After 33 transitions everyone is on the ring. Delete complete
        # turns there and compute the remaining short walk literally.
        big = tuple((i, HORIZON - i) for i in range(len(nxt)))
        expected = list(literal(nxt, cost, discover))
        for i, steps in big:
            turns, rest = divmod(steps - 33, 11)
            (state, total), = literal(nxt, cost, ((i, 33 + rest),))
            expected.append((state, total + turns * sum(cost[:11])))
        verify(nxt, cost, discover + big, tuple(expected))


def cycle():
    n = 251
    nxt = tuple(range(1, n)) + (0,)
    queries = tuple((x, k) for x in range(0, n, 7)
                    for k in (0, 1, 5, n - 1, n, n + 1, HORIZON - x, HORIZON))
    for offset in (0, -999750, 999750):
        # Cost minus offset is a potential difference, including the wrap.
        cost = tuple(offset + 2 * x + 1 - n for x in range(n))
        expected = []
        for x, k in queries:
            y = (x + k) % n
            expected.append((y, k * offset + y * (y - n) - x * (x - n)))
        verify(nxt, cost, queries, tuple(expected))
        verify(nxt, cost, queries[-1:], tuple(expected[-1:]))


def long_tail():
    last = 3073
    nxt = (last + 1,) + tuple(range(last)) + (last + 2, 0)
    cost = (-1000000,) + tuple(range(1, last + 1)) + (13, -125)
    queries = tuple((x, HORIZON) for x in range(last + 1))
    queries += tuple((x, k) for x in range(last, 8, -43)
                     for k in (0, 5, x // 2, x - 1, x, x + 1, x + 2, HORIZON - x))
    expected = []
    for x, k in queries:
        t = min(x, k)
        total = t * (2 * x - t + 1) // 2
        if k <= x:
            expected.append((x - k, total))
        else:
            turns, rem = divmod(k - x, 3)
            state = (0, last + 1, last + 2)[rem]
            total += turns * (-1000112) + (0, -1000000, -999987)[rem]
            expected.append((state, total))
    verify(nxt, cost, queries, tuple(expected))
    verify(nxt, cost, queries[last:last + 1], (expected[last],))
    # Reverse discovery gives a single new segment with the entire tail.
    verify(nxt, cost, queries[:last + 1][::-1], tuple(expected[:last + 1][::-1]))


def disconnected():
    nxt, cost, queries, expected = [], [], [], []
    for i in range(17):
        a = 3 * i
        nxt.extend((a + 1, a, a + 2))
        cost.extend((1000000 - i, i - 999998, -1000000))
        for k in (HORIZON, HORIZON - 1, 0, HORIZON):
            for x in (a, a + 1, a + 2):
                queries.append((x, k))
                if x == a + 2:
                    expected.append((x, -1000000 * k))
                else:
                    pairs, remaining = divmod(k, 2)
                    expected.append((nxt[x] if remaining else x, 2 * pairs + remaining * cost[x]))
    verify(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))
    verify((0,), (1000000,), ((0, HORIZON), (0, 0)), ((0, 10**21), (0, 0)))


if __name__ == "__main__":
    small()
    entry_phase()
    cycle()
    long_tail()
    disconnected()
