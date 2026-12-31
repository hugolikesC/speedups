"""Validate the graph and count neighbor tests in a short forward search."""

import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def until_found(graph, source, target):
    queue = deque([source])
    seen = {source}
    visits = 0
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            visits += 1
            if v == target:
                return visits
            if v not in seen:
                queue.append(v)
                seen.add(v)
    raise AssertionError("target unreachable")


def check(n):
    inputs = example(n)
    assert type(inputs) is tuple and len(inputs) == 2 and inputs == example(n)
    graph, requests = inputs
    assert type(graph) is tuple and 1 <= len(graph) <= 8192
    edges = sum(map(len, graph))
    assert edges <= 24_000
    assert type(requests) is tuple and 2 <= len(requests) <= 1024
    for row in graph + requests:
        assert type(row) is tuple
        assert all(type(v) is int and 0 <= v < len(graph) for v in row)
    assert all(len(pair) == 2 for pair in requests)
    assert requests[0] == (0, 1)
    assert len(set(requests)) == len(requests)

    jobs = requests[1:]
    pages = n + len(jobs) + 1
    assert len(graph) == pages + 2 * len(jobs)
    # Every manual page can reach the last one. No edge returns to a launcher.
    for i in range(pages - 1):
        assert graph[i][0] == i + 1
        assert all(i < v < pages for v in graph[i])
    assert not graph[pages - 1]
    assert {t for _, t in jobs} == set(range(n, pages - 1))
    assert len({s for s, _ in jobs}) == len(jobs)
    for source, target in jobs:
        assert source >= pages and graph[source] == (source + 1,)
        assert graph[source + 1] == (target, 0)

    probes = [until_found(graph, s, t) for s, t in requests]
    assert probes == [1] + [2] * len(jobs)
    batches = (len(jobs) + 127) // 128
    common_edges = sum(map(len, graph[:n]))
    if n == 4096:
        assert (len(graph), edges, batches) == (7166, 23539, 8)
        assert 2 * edges + batches * common_edges == 178150
        assert sum(probes) == 2047


if __name__ == "__main__":
    for size in (1, 4, 127, 128, 129, 1023, 4096):
        check(size)
