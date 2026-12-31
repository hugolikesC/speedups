"""Differential checks and analytic examples for long weighted walks."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    replies = []
    for start, steps in queries:
        visited = [start]
        for _ in range(steps):
            visited.append(nxt[visited[-1]])
        final = visited.pop()
        replies.append((final, sum(cost[state] for state in visited)))
    return tuple(replies)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries)
    for i, (pair, wanted) in enumerate(zip(got, expected)):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == wanted, (len(nxt), i, queries[i], pair, wanted)
    assert got == expected


def graph(rng, n, kind):
    if kind == 0:
        return tuple(rng.randrange(n) for _ in range(n))
    if kind == 1:
        return tuple(range(n))
    order = list(range(n))
    rng.shuffle(order)
    if kind == 2:
        return tuple(order)  # Permutations give disjoint cycles.

    edges = [0] * n
    if kind == 3:
        # A path with a random cycle length, including a single long ring.
        for left, right in zip(order, order[1:]):
            edges[left] = right
        edges[order[-1]] = rng.choice(order)
    elif kind == 4:
        # Multiple branches converge towards one fixed point.
        for i, node in enumerate(order):
            edges[node] = order[i // 2]
    elif kind == 5:
        # Isolated components with independent short tails and cycles.
        first = 0
        while first < n:
            stop = min(n, first + rng.randrange(1, 10))
            for i in range(first, stop):
                edges[order[i]] = order[rng.randrange(first, stop)]
            first = stop
    else:
        for i, node in enumerate(order):
            edges[node] = order[i ^ 1] if (i ^ 1) < n else node
    return tuple(edges)


def random_checks():
    rng = Random(74185)
    for trial in range(560):
        n = rng.randrange(1, 51)
        nxt = graph(rng, n, trial % 7)
        cost = tuple(rng.choice((-1000000, 1000000, 0, rng.randrange(-99, 100)))
                     for _ in range(n))
        queries = []
        for i in range(rng.randrange(28)):
            if i and rng.randrange(6) == 0:
                queries.append(rng.choice(queries))
            else:
                steps = rng.choice((0, 1, 2, 7, 8, 9, n, n + 1, 3 * n, rng.randrange(171)))
                queries.append((rng.randrange(n), steps))
        verify(nxt, cost, tuple(queries))
        if trial % 4 == 0:
            verify(nxt, cost, ((rng.randrange(n), 5 * n + 7),))


def long_random_checks():
    # After n literal steps the walk is necessarily on its cycle.
    # Trace that cycle from the reached phase, independently for each query.
    rng = Random(8437)
    for trial in range(56):
        n = rng.randrange(6, 44)
        nxt = graph(rng, n, trial % 7)
        cost = tuple(rng.randrange(-1000000, 1000001) for _ in range(n))
        queries = tuple((rng.randrange(n), 10**15 - rng.randrange(100)) for _ in range(18))
        expected = []
        for start, steps in queries:
            anchor, paid = literal(nxt, cost, ((start, n),))[0]
            cycle = [anchor]
            while nxt[cycle[-1]] != anchor:
                cycle.append(nxt[cycle[-1]])
            laps, remainder = divmod(steps - n, len(cycle))
            paid += laps * sum(cost[x] for x in cycle)
            paid += sum(cost[x] for x in cycle[:remainder])
            expected.append((cycle[remainder], paid))
        verify(nxt, cost, queries, tuple(expected))
        verify(nxt, cost, queries[:1], tuple(expected[:1]))


def huge_checks():
    h = 10**15
    million = 1000000
    verify((0, 0), (-million, 999999), ((0, h), (1, h), (1, 0), (0, h)),
           ((0, -h * million), (0, 999999 - (h - 1) * million),
            (1, 0), (0, -h * million)))

    # Five steps charge 1,000,092. A walk one step short omits state 1.
    ring = (1, 2, 3, 4, 0)
    fees = (million, -1, 100, -10, 3)
    full = h // 5 * 1000092
    verify(ring, fees, ((2, h), (2, h - 1), (4, h), (2, h)),
           ((2, full), (1, full + 1), (4, full), (2, full)))
    verify(ring, fees, ((2, h),), ((2, full),))

    # The cycle 2,3,4 sums to zero. Both two-step entries leave two
    # additional cycle steps after dropping all complete laps.
    nxt = (1, 2, 3, 4, 2, 3, 5, 7)
    cost = (5, -8, 10, -20, 10, 13, -17, million)
    verify(nxt, cost, ((0, h), (6, h), (1, h), (7, h), (6, 2), (6, h)),
           ((4, -13), (2, -14), (2, -8), (7, h * million), (3, -4), (2, -14)))

    # Discover this descending tail one edge at a time. A request ending
    # near the middle of the tail crosses many previously recorded runs.
    length = 4097
    nxt = (0,) + tuple(range(length))
    cost = (-million,) + tuple(range(1, length + 1))
    queries = [(s, max(9, s // 2)) for s in range(2, length + 1)]
    queries += [(length, k) for k in (length - 1, length, length + 1, h, 0, h - 1)]
    queries += [(s, h) for s in (2, 3, 17, 2049, length, length)]
    queries += [(length, length - s) for s in range(0, length, 31)]
    expected = []
    for s, steps in queries:
        used = min(s, steps)
        descending = used * (2 * s - used + 1) // 2
        expected.append((s - used, descending - (steps - used) * million))
    verify(nxt, cost, tuple(queries), tuple(expected))
    verify(nxt, cost, ((length, h),),
           ((0, length * (length + 1) // 2 - (h - length) * million),))
    verify(nxt, cost, ((length, 83), (length - 1, 92), (length - 2, 125)))


def crossing_checks():
    # A reverse chain ends in a five-cycle. Different query orders cut the
    # cycle at different positions and create unequal path lengths.
    n = 123
    nxt = (4,) + tuple(range(n - 1))
    cost = tuple(7 - i for i in range(n))
    for starts in ((1, 5, 12, 13, 25, 29, 40, 61, 94, 96, 122),
                   (75, 12, 94, 35, 101, 114, 116, 121, 122),
                   (122, 79, 0, 5, 28, 96)):
        first = tuple((s, 311) for s in starts)
        mixed = tuple((s, k) for s in reversed(starts)
                      for k in (0, 2, 7, 9, 10, 16, 27, 55, 72, 81, 111, 122, 123, 124))
        verify(nxt, cost, first + mixed)


if __name__ == "__main__":
    random_checks()
    long_random_checks()
    crossing_checks()
    huge_checks()
