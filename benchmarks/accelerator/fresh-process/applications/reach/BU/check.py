"""Check generation and structural invariants of the import graph."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert result == generate(seed, n, q)

    callers = [[] for _ in graph]
    roots = []
    for source, edges in enumerate(graph):
        assert type(edges) is tuple and len(edges) <= 6
        assert len(set(edges)) == len(edges) and source not in edges
        if not edges:
            roots.append(source)
        for target in edges:
            assert type(target) is int and 0 <= target < n
            callers[target].append(source)
    assert sum(map(len, graph)) <= 6 * n
    assert len(roots) == 1

    # Every module reaches the same runtime. Distances recover the layers.
    depth = [-1] * n
    depth[roots[0]] = 0
    queue = roots[:]
    for target in queue:
        for source in callers[target]:
            if depth[source] < 0:
                depth[source] = depth[target] + 1
                queue.append(source)
    assert len(queue) == n and max(depth) == min(n - 1, 8)
    for source, edges in enumerate(graph):
        assert all(depth[source] - depth[target] in (0, 1) for target in edges)
        assert sum(depth[source] == depth[target] for target in edges) <= 1
    if n >= 127:
        assert min(depth.count(level) for level in range(1, 9)) >= n // 32

    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
    if n == 1:
        assert requests == ((0, 0),) * q
    elif q:
        assert any(t in graph[s] for s, t in requests)
        if q >= 2:
            # No path can climb to a higher layer.
            assert any(depth[s] < depth[t] for s, t in requests)
        if n >= 3 and q >= 3:
            assert any(depth[s] >= depth[t] + 2 for s, t in requests)


if __name__ == "__main__":
    sizes = ((1, 0), (1, 4), (2, 0), (2, 1), (2, 6), (3, 8),
             (9, 13), (10, 40), (127, 30), (3000, 700))
    for seed in (1, 2, 37):
        for n, q in sizes:
            check(seed, n, q)
    check(37, 8192, 8192)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Import graph checks passed")
