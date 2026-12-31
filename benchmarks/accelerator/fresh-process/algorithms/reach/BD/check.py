"""Independent per-request searches for directed reachability."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(graph, requests):
    def reaches(s, t):
        seen = set()
        stack = [s]
        while stack:
            u = stack.pop()
            if u == t:
                return True
            if u not in seen:
                seen.add(u)
                stack.extend(graph[u])
        return False

    return tuple(reaches(s, t) for s, t in requests)


def check(graph, requests, expected=None):
    answer = solve(graph, requests)
    assert type(answer) is tuple and len(answer) == len(requests)
    assert all(type(value) is bool for value in answer)
    if expected is None:
        expected = reference(graph, requests)
    assert answer == expected, (graph, requests, answer, expected)


def boundaries():
    check((), (), ())
    check(((),), ((0, 0),), (True,))
    check(((0, 0),), ())
    check(((), ()), ((0, 1), (1, 0), (1, 1)), (False, False, True))
    graph = ((0, 1, 1), (2, 3), (1, 4), (3, 4), (), (6,), (5,), ())
    requests = ((0, 4), (4, 0), (1, 2), (2, 1), (3, 1), (5, 4), (6, 5),
                (7, 7), (0, 4), (4, 7))
    check(graph, requests, (True, False, True, True, False, False, True,
                            True, True, False))
    check(graph, requests * 1000)
    check(graph, ((0, 2),))
    check(graph, ((3, 7),))
    check(graph, ((0, 6), (2, 7), (3, 7), (5, 7), (4, 7)))

    # Many starts feed two different sinks, one branch reaches both.
    funnels = ((), (0,), (1,), (2, 0), (1,), (), (5,), (6,), (7,), (8,), (1, 8))
    checks = tuple((u, v) for u in range(len(funnels)) for v in (0, 5))
    check(funnels, checks)

    # Exceed both the usual recursion depth and one source-mask batch.
    n = 4105
    chain = tuple((i + 1,) for i in range(n - 1)) + ((),)
    pairs = tuple((i, i + 1) for i in range(n - 1))
    check(chain, pairs + ((0, n - 1), (n - 1, 0), (n - 2, 0), (0, 0)))
    split = chain[:2048] + ((),) + chain[2049:]
    check(split, pairs[::-1] + ((0, n - 1), (2049, 2048), (2049, n - 1)))
    ring = chain[:-1] + ((0,),)
    check(ring, ((0, n - 1), (n - 1, 0), (1, 0), (2, 1), (3, 2)))
    # Separate cycles linked by duplicate exits must stay one-way.
    linked = ((1,), (0, 2, 2, 2, 2, 2), (3,), (2, 4), (4,), (1, 4))
    check(linked, tuple((s, t) for s in range(6) for t in range(6)))


def exhaustive():
    # Self loops keep all four starts active without changing any answer.
    nodes = range(4)
    pairs = tuple((i, j) for i in nodes for j in nodes)
    edges = tuple((i, j) for i, j in pairs if i != j)
    for bits in range(1 << len(edges)):
        graph = [[v] for v in nodes]
        for bit, (u, v) in enumerate(edges):
            if bits & (1 << bit):
                graph[u].append(v)
        check(tuple(map(tuple, graph)), pairs)


def differential():
    rng = random.Random(31947)
    for trial in range(350):
        n = rng.randrange(1, 26)
        graph = []
        for u in range(n):
            degree = rng.randrange(1 + trial % 10)
            row = [rng.randrange(n) for _ in range(degree)]
            if trial % 3 == 0:
                row = [v for v in row if v > u]
            elif trial % 3 == 1:
                row = [v for v in row if u // 6 == v // 6]
            graph.append(tuple(row))
        requests = [(rng.randrange(n), rng.randrange(n)) for _ in range(trial % 75)]
        if trial % 5 == 0:
            requests.extend((i, j) for i in range(n) for j in range(n))
        if trial % 4 == 0:
            requests += requests[:10]
        rng.shuffle(requests)
        check(tuple(graph), tuple(requests))


if __name__ == "__main__":
    boundaries()
    exhaustive()
    differential()
    print("Reachability checks passed")
