"""Check reachability and the two possible directions of each failed search."""

from collections import Counter
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worst import example


def walk(graph, start):
    seen = {start}
    pending = [start]
    visits = 0
    while pending:
        for v in graph[pending.pop()]:
            visits += 1
            if v not in seen:
                seen.add(v)
                pending.append(v)
    return seen, visits


def check(n):
    batch = example(n)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == example(n)
    graph, requests = batch
    assert type(graph) is tuple and 1 <= len(graph) <= 8192
    assert sum(map(len, graph)) <= 24_000
    incoming = [[] for _ in graph]
    for u, row in enumerate(graph):
        assert type(row) is tuple
        for v in row:
            assert type(v) is int and 0 <= v < len(graph)
            incoming[v].append(u)
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < len(graph) for v in pair)

    index = len(graph) - 1
    targets = tuple(range(n, index))
    assert len(targets) == min(n, 512)
    assert graph[index] == targets + (0,) and not incoming[index]
    assert len(requests) == 2 * len(targets)
    if len(requests) > 4:
        uses = Counter(v for pair in requests for v in pair)
        assert all(uses[index] > uses[v] for v in range(index))

    # One closed cycle proves all archive searches have the same reachable set.
    archive, visits = walk(graph, 0)
    assert archive == set(range(n)) and visits == n
    assert all(graph[u] == ((u + 1) % n,) for u in archive)
    assert walk(graph, index)[0] == set(range(len(graph)))
    for i, target in enumerate(targets):
        assert requests[2 * i] == (index, target)
        source, goal = requests[2 * i + 1]
        assert source in archive and goal == target and goal not in archive
        assert graph[target] == () and incoming[target] == [index]
        assert walk(incoming, target) == ({target, index}, 1)


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
