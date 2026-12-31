"""Check shape, reproducibility and basic service properties."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_case(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert 1 <= n <= 8192 and 0 <= q <= 8192
    for source, neighbors in enumerate(graph):
        assert type(neighbors) is tuple
        for dest in neighbors:
            assert type(dest) is int and 0 <= dest < n and dest != source
    assert sum(map(len, graph)) <= 6 * n
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
        assert n == 1 or pair[0] != pair[1]
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
    if n >= 3000:
        arcs = {(a, b) for a, neighbors in enumerate(graph) for b in neighbors}
        assert any((b, a) in arcs for a, b in arcs)
        assert any((b, a) not in arcs for a, b in arcs)
    return result


def check():
    seeds = (0, 37, 951)
    sizes = ((1, 0), (1, 4), (2, 9), (7, 0), (127, 30), (3000, 700))
    for seed in seeds:
        for n, q in sizes:
            graph, requests = check_case(seed, n, q)
            # Extra enquiries must leave the service map and earlier pairs intact.
            other_graph, longer = generate(seed, n, q + 2)
            assert other_graph == graph and longer[:q] == requests

    check_case(121, 8192, 8192)
    samples = tuple(generate(seed, 127, 30) for seed in seeds)
    assert len({graph for graph, _ in samples}) == len(seeds)
    assert len({pairs for _, pairs in samples}) == len(seeds)
    for n, q in ((0, 0), (1, -1)):
        try:
            generate(0, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("Checks passed")


if __name__ == "__main__":
    check()
