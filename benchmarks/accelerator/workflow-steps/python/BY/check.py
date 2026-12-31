"""Literal differential tests and exact long-walk checks."""

from itertools import product
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


HUGE = 10**15


def literal(nxt, cost, queries):
    answers = []
    for start, count in queries:
        assert count <= 200
        trace = [start]
        while len(trace) <= count:
            trace.append(nxt[trace[-1]])
        answers.append((trace[-1], sum(cost[x] for x in trace[:-1])))
    return tuple(answers)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for i, pair in enumerate(actual):
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
        assert pair == expected[i], (i, queries[i], pair, expected[i])


def exhaustive():
    graphs = 0
    for n in range(1, 5):
        cost = (13, -29, 0, 1000000)[:n]
        queries = tuple((i, k) for i in range(n) for k in (0, 1, 8, 9, 10, 19, 37))
        for nxt in product(range(n), repeat=n):
            verify(nxt, cost, queries)
            graphs += 1
    return graphs


def randomized():
    rng = Random(4651)
    for trial in range(512):
        n = rng.randint(1, 45)
        mode = trial % 6
        if mode == 0:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        elif mode == 1:
            perm = list(range(n))
            rng.shuffle(perm)
            nxt = tuple(perm)
        elif mode == 2:
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        elif mode == 3:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        elif mode == 4:
            nxt = tuple(max(0, i - rng.randint(1, 3)) for i in range(n))
        else:
            # Trees that merge into arbitrary positions of a short cycle.
            p = rng.randint(1, min(5, n))
            nxt = tuple(range(1, p)) + (0,) + tuple(rng.randrange(i) for i in range(p, n))
        cost = tuple(rng.choice((-1000000, 0, 1000000, rng.randint(-103, 101))) for _ in nxt)
        m = rng.randrange(24)
        queries = tuple((rng.randrange(n), rng.randrange(96)) for _ in range(m))
        if queries and trial % 3 == 0:
            queries += (queries[0], (queries[0][0], 0), queries[-1])
        verify(nxt, cost, queries)
        if queries:
            verify(nxt, cost, (queries[0],))


def descending_tail():
    # Discover the chain in reverse so each additional state makes a new
    # fragment. Descending costs sum to the difference of triangular numbers.
    length = 4096
    nxt = (0,) + tuple(range(length))
    cost = (-1000000,) + tuple(range(1, length + 1))
    queries = [(i, HUGE) for i in range(1, length + 1)]
    queries.extend((length, distance) for distance in range(length + 2))
    queries.extend(((0, HUGE), (2119, 40), (length, HUGE), (3079, 2048)))
    expected = []
    for start, k in queries:
        end = max(start - k, 0)
        subtotal = (start * (start + 1) - end * (end + 1)) // 2
        expected.append((end, subtotal - max(k - start, 0) * 1000000))
    verify(nxt, cost, tuple(queries), tuple(expected))


def sparse_tail():
    # A long positive tail enters a cycle with net negative cost.
    length = 3011
    ring = (-18, 0, 4, 5)
    nxt = tuple(range(1, length + 4)) + (length,)
    cost = (7,) * length + ring
    queries = (
        (0, HUGE), (100, 37), (1, length - 2), (0, length),
        (0, length + 1), (1, HUGE), (length + 3, HUGE - 1), (0, HUGE),
    )
    expected = []
    for start, k in queries:
        if start + k < length:
            expected.append((start + k, 7 * k))
            continue
        straight = max(length - start, 0)
        phase = max(start - length, 0)
        turns, extra = divmod(k - straight, 4)
        subtotal = 7 * straight - 9 * turns + sum((ring + ring)[phase:phase + extra])
        expected.append((length + (phase + extra) % 4, subtotal))
    verify(nxt, cost, queries, tuple(expected))
    verify(nxt, cost, queries[:1], tuple(expected[:1]))
    verify(nxt, cost, ((0, 27), (17, 132), (length, 97)))


def interior_merge(last_cost):
    # A 5-cycle discovered first, then successively longer paths entering
    # its fourth position. Shorter requests cross unequal fragment lengths.
    ring = (8, -11, 20, 7, last_cost)
    n = 563
    nxt = (1, 2, 3, 4, 0, 3) + tuple(range(5, n - 1))
    cost = ring + (-15,) * (n - 5)
    queries = [(0, HUGE)]
    cursor = 5
    while cursor < n:
        queries.append((cursor, HUGE - cursor))
        cursor += 1 + cursor % 9
    queries.extend((n - 1, k) for k in range(n + 8))
    queries.extend(((9, HUGE), (5, HUGE), (n - 1, HUGE), (2, HUGE - 2)))
    expected = []
    for start, k in queries:
        distance = max(0, start - 4)
        if k < distance:
            expected.append((start - k, -15 * k))
            continue
        phase = 3 if distance else start
        turns, extra = divmod(k - distance, 5)
        subtotal = (24 + last_cost) * turns - 15 * distance
        subtotal += sum((ring + ring)[phase:phase + extra])
        expected.append(((phase + extra) % 5, subtotal))
    verify(nxt, cost, tuple(queries), tuple(expected))


def independent_cycles():
    nxt = tuple(i ^ 1 for i in range(96))
    cost = tuple(1000000 if i % 2 else i - 100 for i in range(96))
    queries = tuple((i, HUGE - j) for j in (0, 1, 0) for i in range(96))
    expected = []
    for i, k in queries:
        turns, odd = divmod(k, 2)
        expected.append((i ^ odd, turns * (cost[i] + cost[i ^ 1]) + odd * cost[i]))
    verify(nxt, cost, queries, tuple(expected))
    verify((0,), (-1000000,), ((0, HUGE),), ((0, -(10**21)),))
    verify((0,), (1000000,), ())


def cross_branches():
    # Build the trunk in fragments. Each additional branch skips the
    # beginning of one such fragment and shares a different suffix.
    rng = Random(4619)
    nxt = [1, 2, 0, 2] + list(range(3, 84))
    queries = [(0, 121)] + [(i, 91) for i in range(9, 85, 5)]
    for junction in (3, 4, 21, 33, 58, 79, 82, 84):
        first = len(nxt)
        nxt.append(junction)
        nxt.extend(range(first, first + 18))
        queries.extend((first + 18, k) for k in (10, 18, 19, 20, 27, 33, 39, 85, 125))
    cost = tuple(rng.randint(-1000000, 1000000) for _ in nxt)
    verify(tuple(nxt), cost, tuple(queries))
    verify(tuple(nxt), cost, tuple(reversed(queries)))


if __name__ == "__main__":
    count = exhaustive()
    randomized()
    descending_tail()
    sparse_tail()
    interior_merge(-24)
    interior_merge(1000000)
    independent_cycles()
    cross_branches()
    print("Verified", count, "tiny graphs, 512 random cases and four analytic families")
