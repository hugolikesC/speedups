"""Check the shape and reproducibility of the recipe workload."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    for u, row in enumerate(graph):
        assert type(row) is tuple and len(row) <= 6
        assert all(type(v) is int and 0 <= v < n and v != u for v in row)
    assert sum(map(len, graph)) <= 6 * n

    pantry = {v for v, row in enumerate(graph) if not row}
    assert len(pantry) == max(1, n // 6)
    for row in graph:
        if row:
            additions = sum(v in pantry for v in row)
            assert 2 <= additions <= 4
            assert len(row) - additions <= 2

    targets = Counter()
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        assert all(type(v) is int and 0 <= v < n for v in request)
        source, target = request
        assert n == 1 or source not in pantry
        targets[target] += 1

    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
    if n >= 127 and q >= 30:
        assert any(v not in pantry for row in graph for v in row)
        busy = sorted((targets[v] for v in pantry), reverse=True)[:3]
        assert sum(busy) > q // 2
        assert len(targets) > 3
    assert result == generate(seed, n, q)


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n, q in ((1, 0), (1, 4), (2, 3), (3, 0), (6, 9), (17, 17),
                     (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
