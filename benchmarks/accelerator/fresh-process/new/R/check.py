"""Check the generated graph and request format independently of any solver."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert result == generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert sum(map(len, graph)) <= 6 * n
    for source, edges in enumerate(graph):
        assert type(edges) is tuple and len(edges) <= 4
        assert len(set(edges)) == len(edges)
        for target in edges:
            assert type(target) is int and 0 <= target < n
            assert target != source and -2 <= target - source <= 4
            if target < source:
                # A backward trigger closes a chain of consecutive effects.
                assert all(i + 1 in graph[i] for i in range(target, source))
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
    if n == 3000 and q == 700:
        assert any(not edges for edges in graph)
        assert any(len(edges) > 1 for edges in graph)
        assert any(v < u for u, edges in enumerate(graph) for v in edges)
        assert any(0 < t - s < 12 for s, t in requests)
        assert any(abs(t - s) > 36 for s, t in requests)


if __name__ == "__main__":
    for seed in (1, 2, 7, 99):
        for n, q in ((1, 0), (1, 4), (2, 5), (17, 3), (127, 30), (3000, 700)):
            check(seed, n, q)
    a, b = generate(1, 127, 30), generate(2, 127, 30)
    assert a[0] != b[0] and a[1] != b[1]
    print("Checks passed.")
