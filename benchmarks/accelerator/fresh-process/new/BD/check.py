"""Check the packing generator without running a reachability solver."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def validate(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert generate(seed, n, q) == result

    for out in graph:
        assert type(out) is tuple
        assert all(type(t) is int and 0 <= t < n for t in out)
    assert sum(map(len, graph)) <= 6 * n
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
        assert n == 1 or graph[pair[0]]

    # Each cell ends at a sink. The ordinary first edge always advances
    # within the cell, so following those edges must reach dispatch.
    first = 0
    for dispatch, out in enumerate(graph):
        if out:
            continue
        assert n == 1 or dispatch > first
        for step in range(first, dispatch):
            links = graph[step]
            assert links[0] in (step + 1, dispatch)
            assert all(first <= t <= dispatch for t in links)
            assert len(set(links)) == len(links) <= 3
        first = dispatch + 1
    assert first == n

    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
    if n >= 3000:
        assert graph.count(()) > 1
        assert any(t < s for s, out in enumerate(graph) for t in out)
        assert any(len(out) == 3 for out in graph)
        assert generate(seed, n, min(q, 12)) == (graph, requests[:12])
    return result


def check():
    sizes = (
        (1, 0), (1, 4), (2, 7), (5, 0), (6, 17),
        (127, 30), (3000, 700), (8192, 8192),
    )
    for n, q in sizes:
        prior = None
        for seed in (7, 281, 1607):
            graph, requests = validate(seed, n, q)
            if prior is not None and n >= 127:
                assert graph != prior[0] and requests != prior[1]
            prior = graph, requests


if __name__ == "__main__":
    check()
    print("All checks passed")
