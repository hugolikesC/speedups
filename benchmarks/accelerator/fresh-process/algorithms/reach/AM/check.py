"""Differential reachability checks against a fresh breadth-first search."""

import os
import random
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def reference(graph, s, t):
    queue = [s]
    seen = {s}
    for v in queue:
        if v == t:
            return True
        for w in graph[v]:
            if w not in seen:
                seen.add(w)
                queue.append(w)
    return False


def check(graph, requests, expected=None):
    direct = tuple(reference(graph, s, t) for s, t in requests)
    if expected is not None:
        assert direct == expected
    result = solve(graph, requests)
    assert type(result) is tuple and len(result) == len(requests)
    assert all(type(value) is bool for value in result)
    if result != direct:
        i = next(i for i, value in enumerate(result) if value != direct[i])
        raise AssertionError((len(graph), requests[i], result[i], direct[i]))


def examples():
    check((), (), ())
    check(((),), ((0, 0),), (True,))
    check(((0, 0),), ((0, 0),) * 31)
    graph = ((1, 1, 0), (2,), (1, 3), (), (4,), (2, 4), ())
    pairs = ((0, 3), (1, 2), (2, 1), (2, 0), (4, 4), (4, 3),
             (5, 4), (5, 0), (6, 0), (6, 6), (0, 3))
    check(graph, pairs, (True, True, True, False, True, False,
                         True, False, False, True, True))
    check(graph, ())
    check(graph, ((5, 1),) * 16384)
    check(graph, ((4, 3),) * 129)
    check(graph, ((3, 6),) * 21)
    check(graph, ((6, 0), (3, 3), (6, 6), (3, 5)))
    check(graph, tuple((s, 3) for s in range(7)))
    # A second branch reaches a live vertex whose DFS frame already returned.
    cross = ((1, 2), (2, 3), (0,), (4, 6), (5,), (4, 6), (6,), (1, 4))
    check(cross, tuple((s, t) for s in range(8) for t in range(8)))

    n = 2049
    line = tuple((i + 1,) for i in range(n - 1))
    ends = ((0, n - 1), (n - 1, 0), (1, 0), (2, 1), (3, n - 1), (50, 50))
    check(line + ((),), ends, (True, False, False, False, True, True))
    check(line + ((0,),), ends, (True,) * len(ends))


def exhaustive():
    # Include each loop so even an otherwise isolated origin takes part
    # in the component search. All non-loop arcs vary independently.
    nodes = range(4)
    choices = []
    for u in nodes:
        other = tuple(v for v in nodes if v != u)
        choices.append(tuple((u,) + tuple(v for j, v in enumerate(other) if mask & (1 << j))
                             for mask in range(8)))
    pairs = tuple(product(nodes, repeat=2))
    for graph in product(*choices):
        check(graph, pairs)


def differential(seed):
    rng = random.Random(seed)
    n = rng.randrange(1, 23)
    nodes = range(n)
    graph = [[] for _ in nodes]
    mode = seed % 5
    for u in nodes:
        for _ in range(rng.randrange(8)):
            v = rng.randrange(n)
            if mode == 0 and u >= v:
                continue
            if mode == 1 and v % 3 != u % 3:
                continue
            if mode == 2 and u // 4 < v // 4:
                continue
            graph[u].append(v)
            if mode == 3:
                graph[u].extend((u, v))
    graph = tuple(map(tuple, graph))
    asks = [(s, t) for s in nodes for t in nodes]
    rng.shuffle(asks)
    check(graph, tuple(asks))
    # A restricted source set can leave whole regions undiscovered.
    starts = rng.sample(nodes, rng.randint(1, n))
    ends = rng.sample(nodes, rng.randint(1, n))
    subset = tuple((rng.choice(starts), rng.choice(ends)) for _ in range(36))
    check(graph, subset + subset[:7])


def mask_boundary():
    # Sparse stars give each search only a few neighbors. Include over
    # 4096 candidate components on either side, then change the cheaper side.
    n = 4097
    leaves = tuple((v,) for v in range(n + 2))
    hubs = tuple((0, i) if i % 2 else (0,) for i in range(1, n + 1))
    graph = leaves + hubs + ((0, 1),)
    probes = ((0, 1),) + tuple((i, 0) for i in range(1, n + 2))
    pairs = tuple((n + 1 + i, i) for i in range(1, n + 1))
    check(graph, probes + pairs)
    check(graph, probes + pairs + ((len(graph) - 1, 1),))


if __name__ == "__main__":
    examples()
    exhaustive()
    for seed in range(320):
        differential(seed)
    mask_boundary()
    print("Passed edge cases, all four-vertex reachability patterns, 320 seeds and both mask directions.")
