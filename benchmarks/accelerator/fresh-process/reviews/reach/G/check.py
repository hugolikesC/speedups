"""Validate the example and the structural counts used in the review."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def reachable(graph, source):
    todo, seen = [source], {source}
    while todo:
        for child in graph[todo.pop()]:
            if child not in seen:
                seen.add(child)
                todo.append(child)
    return seen


def check(n):
    batch = example(n)
    assert type(batch) is tuple and len(batch) == 2 and batch == example(n)
    graph, requests = batch
    assert type(graph) is tuple and 1 <= len(graph) <= 8192
    assert type(requests) is tuple and 1 <= len(requests) <= 1024
    assert sum(map(len, graph)) <= 24000
    for row in graph:
        assert type(row) is tuple and len(row) == len(set(row))
        assert all(type(v) is int and 0 <= v < len(graph) for v in row)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
        s, t = pair
        assert s != t and graph[s][0] == t

    summaries = set(graph[0])
    first = len(graph) - n
    assert summaries == set(range(1, first))
    assert all(not graph[v] for v in summaries)
    assert requests[0] == (0, 1) and requests[1][0] == first
    assert len(requests) == len(summaries) + 1
    assert {t for _, t in requests[1:]} == summaries
    assert len({s for s, _ in requests}) == len(requests)
    assert reachable(graph, 0) == summaries | {0}
    assert reachable(graph, first) == set(range(1, len(graph)))

    # Increasing page IDs rule out cycles. Each page arc joins two full rows.
    arcs = 0
    for page in range(first, len(graph)):
        assert graph[page][0] in summaries
        for child in graph[page][1:]:
            assert page < child <= page + 3
            arcs += 1
    assert arcs == sum(max(0, n - d) for d in (1, 2, 3))
    if n == 4096:
        words = (len(summaries) + 63) // 64
        assert (len(requests), arcs, words) == (821, 12282, 13)
        assert arcs * words == 159666


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("Passed all four structural and operation-count checks.")
