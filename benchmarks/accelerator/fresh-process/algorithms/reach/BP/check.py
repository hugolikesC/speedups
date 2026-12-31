"""Differential and boundary checks for batch reachability."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def reference(graph, requests):
    # Warshall's recurrence with sets, only for small graphs.
    reach = [{u, *edges} for u, edges in enumerate(graph)]
    for mid in range(len(graph)):
        for destinations in reach:
            if mid in destinations:
                destinations.update(reach[mid])
    return tuple(t in reach[s] for s, t in requests)


def verify(graph, requests, expected=None):
    if expected is None:
        expected = reference(graph, requests)
    answer = solve(graph, requests)
    assert type(answer) is tuple and len(answer) == len(requests)
    assert all(type(x) is bool for x in answer)
    assert answer == expected, (graph, requests, expected, answer)


def all_pairs(graph):
    return tuple((s, t) for s in range(len(graph)) for t in range(len(graph)))


def boundaries():
    verify((), (), ())
    verify(((),), (), ())
    verify(((),), ((0, 0),), (True,))
    verify(((0, 0),), ((0, 0),) * 65536, (True,) * 65536)
    graph = ((1, 1), (2,), (0, 2, 3), (), (3,), (6,), (5,), ())
    verify(graph, ((1, 0), (0, 3), (3, 2), (0, 4), (4, 3), (7, 7)),
           (True, True, False, False, True, True))
    verify(graph, all_pairs(graph) * 4)
    verify(graph, ((4, 0),) * 16384, (False,) * 16384)
    # A hub, parallel edges, dead ends and a separate cycle.
    graph = (tuple(range(1, 25)) * 3,) + tuple(
        (0, 0) if u % 2 else () for u in range(1, 25)) + ((26,), (25,))
    verify(graph, all_pairs(graph))
    verify(graph, all_pairs(graph)[::-1])

    # Longer than the usual recursion limit. Include both directions and
    # many questions concentrated on one endpoint.
    n = 1537
    path = tuple((i, i + 1, i + 1) for i in range(n - 1)) + ((),)
    pairs = tuple((i, n - i - 1) for i in range(n))
    pairs += tuple((i, n // 3) for i in range(n))
    pairs += tuple((n // 2, i) for i in range(n))
    verify(path, pairs, tuple(s <= t for s, t in pairs))
    verify(path, ((0, n - 1),), (True,))
    verify(path, ((n - 1, 0),), (False,))
    verify(path, tuple((n // 2, t) for t in range(n)),
           tuple(t >= n // 2 for t in range(n)))
    verify(path, tuple((s, n // 2) for s in range(n)),
           tuple(s <= n // 2 for s in range(n)))
    # A long first traversal consumes the forward budget before the remaining
    # pairs are solved with two stacks and the same visited array.
    mixed = ((10, 6), (40, 8), (9, 90), (4, 999), (21, 17), (0, n - 1))
    verify(path, mixed, tuple(s <= t for s, t in mixed))
    verify(path[:-1] + ((0,),), pairs, (True,) * len(pairs))

    # Three branches have a shared entry and exit but no route between them.
    branches = [(1, 11, 21)]
    for u in range(1, 31):
        branches.append((u + 1,) if u % 10 else (31,))
    branches.append((31,))
    fork = tuple(branches)
    verify(fork, all_pairs(fork))
    verify(fork, all_pairs(fork)[::-1])


def seeded():
    for seed in range(360):
        rng = random.Random(seed)
        n = rng.randrange(1, 40)
        family = seed % 6
        rows = []
        for u in range(n):
            edges = [rng.randrange(n) for _ in range(rng.randrange(7))]
            if family == 0:
                edges = [v for v in edges if v > u]
            elif family == 1:
                edges = [v for v in edges if v % 3 == u % 3]
            elif family == 2:
                edges = edges[:1]
            elif family == 3:
                edges.extend((u, (u + 1) % n))
            elif family == 4:
                edges = [v for v in edges if v // 4 >= u // 4]
            if edges and rng.randrange(3) == 0:
                edges.extend([edges[0]] * rng.randint(2, 19))
            rows.append(tuple(edges))
        graph = tuple(rows)
        requests = list(all_pairs(graph))
        rng.shuffle(requests)
        queries = tuple(requests)
        verify(graph, queries + queries[:17])
        verify(graph, queries[:seed % 11])
        verify(graph, tuple((u, seed % n) for u in range(n)))
        verify(graph, tuple((seed % n, u) for u in range(n)))


if __name__ == "__main__":
    boundaries()
    seeded()
    print("Passed boundary checks and 360 seeded differential cases.")
