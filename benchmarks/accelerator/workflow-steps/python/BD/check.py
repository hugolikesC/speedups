"""Check deterministic walks by literal replay and independent identities."""

import os
from itertools import product
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def literal(nxt, cost, queries):
    assert sum(steps for _, steps in queries) <= 30000
    out = []
    for x, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        out.append((x, total))
    return tuple(out)


def check(nxt, cost, queries, expected=None):
    assert 1 <= len(nxt) == len(cost) <= 200000
    assert all(0 <= x < len(nxt) for x in nxt)
    assert all(abs(c) <= 1000000 for c in cost)
    assert all(0 <= x < len(nxt) and 0 <= k <= 10**15 for x, k in queries)
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries) == len(expected)
    for query, result, target in zip(queries, got, expected):
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is type(result[1]) is int
        assert result == target, (len(nxt), query, result, target)


def small():
    rng = Random(598126)
    for trial in range(480):
        n = rng.randint(1, 37)
        nxt = tuple(rng.randrange(n) for _ in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        queries = tuple((rng.randrange(n), rng.randrange(5*n + 1))
                        for _ in range(rng.randrange(36)))
        if trial % 7 == 0:
            queries = queries[:1]
        elif trial % 3 == 0:
            queries += queries[:4] + ((0, 0),)
        check(nxt, cost, queries)
    for n in range(1, 5):
        cost = (-7, 7, 0, 19)[:n]
        queries = tuple((i, k) for i in range(n) for k in (0, 1, 3, 4, 5, 6, 11, 20))
        for nxt in product(range(n), repeat=n):
            check(nxt, cost, queries)
            check(nxt, cost, queries[::-1])


def branches():
    # Siblings join the original stretch at different depths, including
    # within its cycle. Short twigs on each sibling force multiple joins.
    links = list(range(1, 24)) + [19]
    starts = [0]
    for target in (2, 15, 21, 2, 7, 12):
        base = len(links)
        links.extend((base + 1, base + 2, target))
        starts.append(base)
        for tip in (base, base + 1, base + 2):
            starts.append(len(links))
            links.append(tip)
    nxt = tuple(links)
    cost = tuple(i*i - 39*i + 5 for i in range(len(nxt)))
    queries = tuple((i, k) for i in starts for k in range(5, 34))
    check(nxt, cost, queries)
    check(nxt, cost, queries[::-1])

    # Sparse indexing, with multiple pending answers on the same twig.
    nxt = (0,) + tuple(range(1023))
    cost = tuple(i - 71 for i in range(1024))
    queries = ((200, 170), (201, 140), (202, 135), (203, 199),
               (203, 181), (203, 199), (204, 3), (204, 81))
    check(nxt, cost, queries)


def huge():
    limit = 10**15
    check((0,), (-1000000,), ((0, limit),), ((0, -10**21),))
    check((0,), (1000000,), ((0, limit), (0, 0), (0, limit)),
          ((0, 10**21), (0, 0), (0, 10**21)))

    # The two rings have opposite directions and zero or negative mean.
    # Every other state is fixed, so these queries touch a sparse subset.
    nxt = list(range(1024))
    cost = [0] * len(nxt)
    queries, expected = [], []
    for start, size, direction, drift in ((73, 13, -1, 0), (908, 17, 1, -17000)):
        for j in range(size):
            x = start + j
            y = start + (j + direction) % size
            nxt[x] = y
            cost[x] = drift + x*x - y*y
        for j, steps in ((3, limit), (2, limit - 1), (0, size), (6, 0)):
            x = start + j
            y = start + (j + direction * steps) % size
            queries.append((x, steps))
            expected.append((y, drift * steps + x*x - y*y))
    check(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))
    check(tuple(nxt), tuple(cost), (queries[4],), (expected[4],))

    # Independent two-state cycles with distinct positive and negative sums.
    pairs = tuple(i ^ 1 for i in range(128))
    costs = tuple(50 - i for i in range(128))
    walks = tuple((i, limit - i % 3) for i in range(128))
    targets = []
    for start, length in walks:
        turns, odd = divmod(length, 2)
        weight = costs[start] + costs[pairs[start]]
        targets.append((start ^ odd, turns * weight + odd * costs[start]))
    check(pairs, costs, walks, tuple(targets))

    # A long descending tail enters an eleven-state ring. Potentials
    # telescope even on paths passing through thousands of one-node runs.
    n = 4099
    nxt = (10,) + tuple(range(n - 1))
    potential = tuple((43 if i % 2 else -43) * i for i in range(n))
    cost = tuple(200000 + potential[i] - potential[y] for i, y in enumerate(nxt))
    queries = tuple((i, 5 + i % 67) for i in range(n))
    queries += tuple((n - 1, k) for k in
                     (0, 1, n - 12, n - 11, n - 1, n, n + 11, limit - 1, limit))
    answers = []
    for x, steps in queries:
        y = x - steps
        if y < 0:
            y %= 11
        answers.append((y, 200000 * steps + potential[x] - potential[y]))
    expected = tuple(answers)
    check(nxt, cost, queries, expected)
    check(nxt, cost, queries[::-1], expected[::-1])
    check(nxt, cost, queries[-1:], expected[-1:])


if __name__ == "__main__":
    small()
    branches()
    huge()
    print("Verified 480 random graphs, every graph through four states, branches and huge walks")
