"""Check the shape and repeatability of synthetic assembly catalogues."""

from pathlib import Path
import sys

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

    active = set()
    mutual = set()
    for node, parts in enumerate(graph):
        assert type(parts) is tuple
        if parts:
            active.add(node)
            assert 2 <= len(parts) <= 6
        for part in parts:
            assert type(part) is int and 0 <= part < n
            if node in graph[part]:
                mutual.add((min(node, part), max(node, part)))
    assert len(mutual) <= (n + 47) // 48

    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
        return

    assert 0 < len(active) < n
    for i in range(0, q, len(active)):
        sweep = requests[i:i + len(active)]
        sources = {s for s, _ in sweep}
        assert sources <= active and len(sources) == len(sweep)
    if n >= 127 and q:
        assert len({t for _, t in requests}) >= min(q, n) // 3
    if n == 3000:
        assert mutual
        assert any(len(set(row)) < len(row) for row in graph)


if __name__ == "__main__":
    for seed in (1, 7, 31):
        for n, q in ((1, 0), (1, 4), (2, 7), (7, 39), (48, 0), (49, 1),
                     (127, 30), (127, 225), (3000, 700)):
            check(seed, n, q)
        assert generate(seed, 127, 0)[0] == generate(seed, 127, 30)[0]
    assert generate(1, 127, 30) != generate(7, 127, 30)
    print("Assembly generator checks passed")
