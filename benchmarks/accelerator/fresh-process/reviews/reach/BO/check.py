"""Verify the local witnesses and the archive's two reachable checklists."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def finish_order(graph, source):
    """Find depth-first finish order and reject any edge to an active page."""
    state = bytearray(len(graph))
    stack = [(source, iter(graph[source]))]
    state[source] = 1
    order = []
    while stack:
        page, links = stack[-1]
        child = next(links, None)
        if child is None:
            state[page] = 2
            order.append(page)
            stack.pop()
        elif state[child] == 0:
            state[child] = 1
            stack.append((child, iter(graph[child])))
        else:
            assert state[child] == 2
    assert len(order) == len(graph)
    return order


def check(n):
    result = example(n)
    assert type(result) is tuple and len(result) == 2 and result == example(n)
    graph, requests = result
    assert type(graph) is tuple and 1 <= len(graph) <= 8192
    assert type(requests) is tuple and len(requests) == min(n, 1024)
    assert len(graph) == n + 3 * len(requests)
    assert sum(map(len, graph)) <= 24000
    for row in graph:
        assert type(row) is tuple and len(set(row)) == len(row)
        assert all(type(v) is int and 0 <= v < len(graph) for v in row)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
        s, t = pair
        assert s != t and len(graph[s]) == 2 and t not in graph[s]
        assert graph[graph[s][0]] == (t,)
        assert graph[t] == ()

    q = len(requests)
    assert len({s for s, _ in requests}) == q
    targets = tuple(t for _, t in requests)
    selected = set(targets)
    assert len(selected) == q
    order = finish_order(graph, requests[0][0])
    assert tuple(v for v in order if v in selected) == targets

    # Induction over notes. Only the first note leads out of the archive.
    base = len(graph) - n
    assert set(graph[base]) == {targets[0], targets[-1]}
    internal = 0
    for page in range(base + 1, len(graph)):
        assert graph[page] and all(base <= v < page for v in graph[page])
        internal += len(graph[page])
    assert internal == sum(min(i, 5) for i in range(n))
    if n == 4096:
        assert sum(map(len, graph)) == 23539
        assert internal == 20465 and internal * ((q + 63) // 64) == 327440


if __name__ == "__main__":
    for size in (1, 4, 5, 6, 63, 64, 65, 127, 1024, 4096):
        check(size)
    print("Graph structure and traversal checks passed.")
