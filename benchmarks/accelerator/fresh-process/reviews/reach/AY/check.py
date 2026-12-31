"""Verify the two search directions on the build graph."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worst import example


def explore(graph, start):
    reached = {start}
    pending = [start]
    edge_count = 0
    while pending:
        u = pending.pop()
        edge_count += len(graph[u])
        for v in graph[u]:
            if v not in reached:
                reached.add(v)
                pending.append(v)
    return reached, edge_count


def check(n):
    batch = example(n)
    assert type(batch) is tuple and len(batch) == 2 and batch == example(n)
    graph, requests = batch
    assert type(graph) is tuple and 0 < len(graph) <= 8192
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    incoming = [[] for _ in graph]
    for u, row in enumerate(graph):
        assert type(row) is tuple
        for v in row:
            assert type(v) is int and 0 <= v < len(graph)
            incoming[v].append(u)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int and 0 <= x < len(graph) for x in pair)

    roots = {s for s, _ in requests}
    k = len(roots)
    assert len(requests) == len({t for _, t in requests}) == 2 * k
    assert len(graph) == 4 * k + n
    edges = sum(map(len, graph))
    assert edges == 4 * k + n - 1 <= 24000

    # Each target has exactly two ancestors and only its own job can reach it.
    for j, (s, t) in enumerate(requests):
        ancestors, scans = explore(incoming, t)
        assert scans == 2 and len(ancestors) == 3
        assert (s in ancestors) == (j % 2 == 0)
        assert s == j // 2

    # Every source expands one private publisher and the same shared subtree.
    degree_sum = 0
    for s in roots:
        assert len(graph[s]) == 2
        publisher, common = graph[s]
        assert common == 4 * k and len(graph[publisher]) == 2
        assert all(not graph[v] for v in graph[publisher])
        degree_sum += len(graph[publisher]) + len(graph[common])
    assert degree_sum == k * (n + 1)
    assert all(not graph[v] for v in graph[4 * k])
    for s in (0, k - 1):
        reached, scans = explore(graph, s)
        assert scans == n + 3
        assert requests[2 * s][1] in reached and requests[2 * s + 1][1] not in reached
    if n == 4096:
        assert degree_sum > 2 * edges
        assert k * (n + 3) == 2_098_688
        assert 2 * edges + 4 * k == 14_334
        assert 2 * k + 2 * edges + 4 * k == 15_358


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
