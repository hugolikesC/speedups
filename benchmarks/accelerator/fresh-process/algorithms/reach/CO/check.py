"""Differential checks against separate searches with a visited set."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reachable(graph, source, target):
    todo = [source]
    seen = set()
    while todo:
        u = todo.pop()
        if u == target:
            return True
        if u not in seen:
            seen.add(u)
            todo.extend(graph[u])
    return False


def check(graph, requests):
    expected = tuple(reachable(graph, s, t) for s, t in requests)
    actual = solve(graph, requests)
    assert type(actual) is tuple and all(type(x) is bool for x in actual)
    assert len(actual) == len(requests)
    for request, result, wanted in zip(requests, actual, expected):
        assert result is wanted, (len(graph), request, result, wanted)


def pairs(n):
    return tuple((a, b) for a in range(n) for b in range(n))


def boundaries():
    check((), ())
    check(((),), ((0, 0),))
    check(((0, 0),), ((0, 0),) * 15)
    check(((),) * 8, pairs(8))
    graph = ((1, 1), (2, 2), (1, 3), (3,), (5,), (4, 0), (), (7, 6))
    check(graph, ())
    check(graph, pairs(len(graph)))
    check(graph, ((5, 3), (5, 7), (1, 1), (3, 4)) * 1024)
    check(graph, ((4, 3),) * 512)
    check(graph, tuple((s, 3) for s in range(8)) * 40)
    check(graph, pairs(8) * 5 + ((0, 7),) * 1024)
    check(graph, ((7, 6), (4, 3)))
    # Deep paths and one large cycle, without changing the recursion limit.
    n = 1700
    chain = tuple((u + 1,) for u in range(n - 1))
    requests = ((0, n - 1), (1, 0), (3, 1), (80, 120), (n - 1, 0), (23, 23))
    check(chain + ((),), requests)
    check(chain + ((0,),), requests)
    check(((),) + tuple((u,) for u in range(n - 1)), requests)

    # Interleaved chains leave many gaps in the DFS intervals. Cross the bit
    # batch boundary with direct hits, then change the smaller endpoint set.
    graph = ((), (0,), (0,)) + tuple((0, u - 2) for u in range(3, 4106))
    asks = ((1, 0), (2, 0)) + tuple((u, u - 2) for u in range(3, 4103))
    check(graph, asks + ((4102, 1), (4101, 2)))
    check(graph, asks + ((4105, 1), (4102, 1), (4101, 2)))


def exhaustive():
    edges = tuple((s, t) for s, t in pairs(4) if s != t)
    requests = pairs(4)
    for flags in range(1 << len(edges)):
        rows = [[u] for u in range(4)]
        for i, (s, t) in enumerate(edges):
            if flags & (1 << i):
                rows[s].append(t)
        check(tuple(map(tuple, rows)), requests)


def randomized():
    for seed in range(400):
        rng = Random(seed)
        n = rng.randrange(1, 20)
        order = list(range(n))
        rng.shuffle(order)
        rows = [[] for _ in range(n)]
        for _ in range(rng.randrange(6 * n + 1)):
            a, b = rng.randrange(n), rng.randrange(n)
            if seed % 3 == 0:
                a, b = min(a, b), max(a, b)
            elif seed % 3 == 1 and a // 4 > b // 4:
                a, b = b, a
            rows[order[a]].append(order[b])
        graph = tuple(map(tuple, rows))
        requests = list(pairs(n))
        rng.shuffle(requests)
        check(graph, tuple(requests))
        check(graph, tuple(requests[:rng.randrange(n + 1)]) * 2)


if __name__ == "__main__":
    boundaries()
    exhaustive()
    randomized()
    print("Reachability checks passed")
