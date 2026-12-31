"""Validate the immutable graph, local transitions and recurring checkpoints."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    graph, requests = batch
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert sum(map(len, graph)) <= 6 * n

    ends = []
    for frame, moves in enumerate(graph):
        assert type(moves) is tuple and len(moves) <= 5
        for target in moves:
            assert type(target) is int and 0 <= target < n
            assert -3 <= target - frame <= 2
        if frame + 1 not in moves:
            ends.append(frame + 1)
    assert ends[-1] == n and 1 <= len(ends) <= 4
    assert (len(ends) == 1) == (n < 96)
    if n >= 3000:
        assert any(i in moves for i, moves in enumerate(graph))
        assert any(j < i for i, moves in enumerate(graph) for j in moves)
        assert any(i + 2 in moves for i, moves in enumerate(graph))
        assert any(len(set(moves)) < len(moves) for moves in graph)

    sources = set()
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        assert all(type(v) is int and 0 <= v < n for v in request)
        sources.add(request[0])
    if q > 8:
        assert len(sources) < q
    if n == 1:
        assert requests == ((0, 0),) * q

    start = 0
    for end in ends:
        length = end - start
        assert length in (n // len(ends), (n + len(ends) - 1) // len(ends))
        for moves in graph[start:end]:
            assert all(start <= target < end for target in moves)
        resumes = [s for s in sources if start < s < end]
        assert len(resumes) <= 1
        assert all(start + length // 3 <= s < end - length // 3 for s in resumes)
        start = end


if __name__ == "__main__":
    for seed in (1, 2, 37):
        for n, q in ((1, 0), (1, 4), (2, 12), (3, 5), (48, 0), (95, 19),
                     (96, 31), (127, 30), (192, 53), (3000, 700)):
            check(seed, n, q)
    check(1, 8192, 8192)
    print("Graph, request, locality and reproducibility checks passed.")
