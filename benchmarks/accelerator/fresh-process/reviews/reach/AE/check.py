"""Verify the closed manual and the short alternative paths."""

import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def discovery_cost(graph, pair, fifo):
    """Count inspected edges up to discovery with a queue or stack."""
    source, target = pair
    seen = {source}
    pending = deque([source])
    inspected = 0
    while pending:
        u = pending.popleft() if fifo else pending.pop()
        for v in graph[u]:
            inspected += 1
            if v == target:
                return inspected
            if v not in seen:
                pending.append(v)
                seen.add(v)
    raise AssertionError("missing checklist")


def check(n):
    data = example(n)
    assert data == example(n) and type(data) is tuple and len(data) == 2
    graph, requests = data
    assert type(graph) is tuple and len(graph) <= 8192
    assert type(requests) is tuple and len(requests) == min(n, 1024)
    q = len(requests)
    d = min(n - 1, 4)
    assert len(graph) == n + 3 * q
    assert sum(map(len, graph)) == n * d + 3 * q <= 24_000
    for row in graph + requests:
        assert type(row) is tuple
        assert all(type(x) is int and 0 <= x < len(graph) for x in row)

    # The next-page links form a cycle. No manual page can escape it.
    for i, row in enumerate(graph[:n]):
        assert len(row) == len(set(row)) == d and all(v < n for v in row)
        if n > 1:
            assert (i + 1) % n in row

    assert len({s for s, t in requests}) == len({t for s, t in requests}) == q
    for pair in requests:
        source, target = pair
        guide, topic = graph[source]
        assert topic < n <= min(source, guide, target)
        assert len({source, guide, target}) == 3 and graph[guide] == (target,)
        assert not graph[target] and discovery_cost(graph, pair, True) == 3

    # Sample the stack order at both ends without scanning the manual q times.
    for pair in (requests[0], requests[-1]):
        assert discovery_cost(graph, pair, False) == n * d + 3


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
