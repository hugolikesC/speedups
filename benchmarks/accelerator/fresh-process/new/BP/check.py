"""Check reproducibility, channel geometry and sampling bounds."""

import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check_case(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert 1 <= n <= 8192 and 0 <= q <= 8192

    width = isqrt((n + 1) // 2)
    edges = 0
    for pool, links in enumerate(graph):
        assert type(links) is tuple and len(links) == len(set(links)) <= 4
        edges += len(links)
        row, col = divmod(pool, width)
        for other in links:
            assert type(other) is int and 0 <= other < n
            y, x = divmod(other, width)
            assert abs(y - row) + abs(x - col) == 1
            if y <= row:
                assert pool in graph[other]
    assert edges <= 6 * n

    distant_targets = set()
    for query in requests:
        assert type(query) is tuple and len(query) == 2
        assert all(type(v) is int and 0 <= v < n for v in query)
        source, target = query
        row, col = divmod(source, width)
        y, x = divmod(target, width)
        if abs(row - y) > 4 or abs(col - x) > 2:
            distant_targets.add(target)
    assert len(distant_targets) <= (n + 31) // 32
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q


def check():
    seeds = (1, 2, 73)
    for seed in seeds:
        for n, q in ((1, 0), (1, 4), (2, 9), (7, 14), (33, 35),
                     (127, 30), (3000, 700)):
            check_case(seed, n, q)
    check_case(17, 8192, 8192)
    samples = tuple(generate(seed, 127, 30) for seed in seeds)
    assert len({g for g, _ in samples}) == len(seeds)
    assert len({r for _, r in samples}) == len(seeds)
    for n, q in ((0, 0), (1, -1)):
        try:
            generate(1, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid dimensions accepted")


if __name__ == "__main__":
    check()
    print("All workload checks passed.")
