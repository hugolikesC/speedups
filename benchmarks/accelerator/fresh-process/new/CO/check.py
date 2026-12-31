"""Check the generator contract and the structure of each interview."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q

    owner = {}
    first = edges = 0
    for line, options in enumerate(graph):
        assert type(options) is tuple and len(options) <= 5
        assert all(type(v) is int and 0 <= v < n for v in options)
        assert len(set(options)) == len(options)
        edges += len(options)
        owner[line] = first
        if not options:
            # Only closing lines are terminal. Each interview stays separate.
            entered = set()
            for src in range(first, line):
                for dst in graph[src]:
                    assert first <= dst <= line
                    if src < dst:
                        entered.add(dst)
            assert entered == set(range(first + 1, line + 1))
            first = line + 1
    assert first == n and edges <= 6 * n

    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < n for v in pair)
        s, t = pair
        assert owner[s] == owner[t]
        if s == t:
            assert owner[s] == s and graph[s] == ()
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
    if n >= 127:
        assert any(len(row) > 1 for row in graph)
        assert any(v < i for i, row in enumerate(graph) for v in row)
    extended_graph, extended_requests = generate(seed, n, q + 1)
    assert extended_graph == graph and extended_requests[:-1] == requests
    return graph


def main():
    seeds = (7, 42, 213)
    for n, q in ((1, 0), (1, 4), (2, 8), (3, 3), (17, 0), (127, 30), (3000, 700)):
        variants = {check(seed, n, q) for seed in seeds}
        if n >= 127:
            assert len(variants) == len(seeds)
    for n, q in ((0, 1), (1, -1)):
        try:
            generate(7, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("Checks passed")


if __name__ == "__main__":
    main()
