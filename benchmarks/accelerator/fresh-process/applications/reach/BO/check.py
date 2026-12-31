"""Check room labels, request bounds and the structure of the suite layout."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_layout(graph):
    # Ignoring direction, every component fits around one or two adjacent foyers.
    neighbors = [set() for _ in graph]
    for room, row in enumerate(graph):
        for other in row:
            assert room != other
            neighbors[room].add(other)
            neighbors[other].add(room)

    seen = set()
    for room in range(len(graph)):
        if room in seen:
            continue
        component = {room}
        pending = [room]
        while pending:
            current = pending.pop()
            for other in neighbors[current]:
                if other not in component:
                    component.add(other)
                    pending.append(other)
        assert len(component) <= 24
        if len(component) > 1:
            assert any(
                neighbors[a] | neighbors[b] == component
                for a in component for b in neighbors[a]
            )
        seen.update(component)

    if len(graph) >= 3000:
        assert any(not row for row in neighbors)
        assert any(len(row) > len(set(row)) for row in graph)
        assert any(a in graph[b] for a, row in enumerate(graph) for b in row)
        assert any(a not in graph[b] for a, row in enumerate(graph) for b in row)


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    for row in graph:
        assert type(row) is tuple
        assert all(type(v) is int and 0 <= v < n for v in row)
    assert sum(map(len, graph)) <= 6 * n
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
    if n == 1:
        assert graph == ((),)
        assert requests == ((0, 0),) * q
    check_layout(graph)
    assert generate(seed, n, 0) == (graph, ())
    assert generate(seed, n, q) == result


if __name__ == "__main__":
    for seed in (1, 2, 19):
        for n, q in ((1, 0), (1, 4), (2, 7), (12, 5), (24, 37), (127, 30), (3000, 700)):
            check(seed, n, q)
    check(37, 8192, 8192)
    print("Room routing checks passed.")
