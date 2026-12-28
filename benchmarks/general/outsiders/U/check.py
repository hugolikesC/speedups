"""Compare a reviewed trial module with an independent distance calculation."""

import importlib.util
import sys

from workloads import _shortcuts, cases, label, special


def reference(graph, limit):
    # Relax all allowed edges until no distance decreases.
    n = len(graph)
    dist = [n] * n
    dist[0] = 0
    for _ in range(n - 1):
        changed = False
        for u, edges in enumerate(graph):
            for v, cost in edges:
                if cost <= limit and dist[u] + 1 < dist[v]:
                    dist[v] = dist[u] + 1
                    changed = True
        if not changed:
            break
    return tuple(-1 if d == n else d for d in dist)


def check(trial, payload):
    kind, graph, requests = payload
    assert kind == "hops" and type(payload) is type(graph) is type(requests) is tuple
    assert graph and len(repr(payload)) < 2**20
    for edges in graph:
        assert type(edges) is tuple
        for edge in edges:
            v, cost = edge
            assert type(edge) is tuple and type(v) is type(cost) is int
            assert 0 <= v < len(graph) and 0 <= cost < 1 << 256
    assert all(type(q) is int and 0 <= q < 1 << 256 for q in requests)
    expected = tuple(reference(graph, q) for q in requests)
    assert len(repr(expected)) < 2**20
    for solve in (trial.direct, trial.strong, trial.optimized, special):
        result = solve(payload)
        assert type(result) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in result)
        assert result == expected, (solve.__name__, payload)
        prefix = requests[:len(requests) // 2]
        assert solve((kind, graph, prefix)) == expected[:len(prefix)]
        assert result == expected
    return expected


def main(path):
    spec = importlib.util.spec_from_file_location("distance_trial", path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)

    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(text) is str and text.isascii() and 0 < len(text) <= 80 for text in names)
    previous = {}
    for seed in (1, 2):
        suite = cases(seed)
        assert type(suite) is dict and tuple(suite) == ("ordinary", "adverse")
        assert suite == cases(seed)
        for name, payload in suite.items():
            _, graph, requests = payload
            if previous:
                assert graph != previous[name][1] and requests != previous[name][2]
            check(trial, payload)
            print(seed, name, len(graph), "samples", sum(map(len, graph)),
                  "chords", len(requests), "queries")
        previous = suite

    # Height halfway between 0 and 1 has a half-unit error rounded up.
    small = _shortcuts((0, 0, 1))
    assert small == (((1, 0), (2, 1)), ((2, 0),), ())
    assert check(trial, ("hops", small, (0, 1, 0))) == (
        (0, 1, 2), (0, 1, 1), (0, 1, 2))
    assert check(trial, ("hops", _shortcuts((3,) * 10), (0,)))[0][-1] == 2
    check(trial, ("hops", ((),), ()))
    top = (1 << 256) - 1
    # Parallel edges, ties, cycles, an isolated vertex and a maximal limit.
    graph = (((0, 0), (2, 5), (2, 2), (3, top)), ((3, 1),),
             ((1, 2), (0, 0), (3, 9)), ((2, 0),), ())
    check(trial, ("hops", graph, (top, 2, 1, 0, 9, 8, top - 1, 2)))
    print("All full answers and prefix checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
