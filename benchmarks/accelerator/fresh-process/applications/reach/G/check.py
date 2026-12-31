"""Check the synthetic railway's structure without answering route queries."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def components(graph, reciprocal_only=False):
    # Group endpoints of all links or just pairs served in both directions.
    parent = list(range(len(graph)))

    def root(v):
        while v != parent[v]:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    for u, row in enumerate(graph):
        for v in row:
            if not reciprocal_only or u in graph[v]:
                parent[root(v)] = root(u)
    return tuple(root(v) for v in range(len(graph)))


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    for row in graph:
        assert type(row) is tuple
        assert all(type(v) is int and 0 <= v < n for v in row)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
    assert sum(map(len, graph)) <= 6 * n
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
        return

    for u, row in enumerate(graph):
        mutual = {v for v in row if u in graph[v]}
        assert u not in row and len(mutual) >= min(2, n - 1)
    region = components(graph)
    sizes = Counter(region).values()
    assert max(sizes) - min(sizes) <= 1
    assert (len(sizes) > 1) == (n >= 6)
    if n >= 3000 and q >= 700:
        assert any(len(set(row)) < len(row) for row in graph)
        # Contracting reciprocal links leaves a forest of inbound transfers.
        local = components(graph, reciprocal_only=True)
        links = {(local[u], local[v]) for u, row in enumerate(graph)
                 for v in row if local[u] != local[v]}
        assert len(links) == len(set(local)) - len(sizes) > 0
        assert any(region[s] == region[t] and s != t for s, t in requests)
        assert any(region[s] != region[t] for s, t in requests)


if __name__ == "__main__":
    for seed in (1, 2, 37):
        for n, q in ((1, 0), (1, 4), (2, 5), (5, 1), (6, 0), (127, 30), (3000, 700)):
            check(seed, n, q)
    check(1, 8192, 8192)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Passed graph, train loop, region, request and repeatability checks.")
