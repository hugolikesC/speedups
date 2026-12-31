"""Check graph and request construction on synthetic Markdown records."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import build


def checked(docs):
    batch = build(docs)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == build(docs)
    graph, requests = batch
    assert type(graph) is tuple and len(graph) == len(docs) <= 8192
    assert sum(map(len, graph)) <= 49_152
    for i, neighbors in enumerate(graph):
        assert type(neighbors) is tuple
        assert all(type(v) is int and 0 <= v < len(graph) for v in neighbors)
        assert all(v in docs[i][2] for v in neighbors)
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(requests) == len(set(requests))
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
        assert pair[0] != pair[1]
    return batch


def main():
    assert checked((("README.md", b"", ()),)) == (((),), ())
    docs = (
        ("Benchmarks/Étude.md", "# Mesures en µs".encode(), ()),
        ("Guide/First steps.md", b"# Getting Started\n", (3, 2, 2, 1)),
        ("README.md", "# Bienvenue à tous".encode(), (1, 3, 3)),
        ("benchmarks/README.md", b"# Reports", (0,)),
        ("notes.md", b"# Notes\nA benchmark appears in the prose.", (2,)),
        ("résultats.md", "# Données de benchmarking – 測試".encode(), (4,)),
    )
    graph, requests = checked(docs)
    assert graph == tuple(row[2] for row in docs)
    assert requests == (
        (2, 0), (2, 3), (2, 5), (1, 0), (1, 3), (1, 5), (3, 0), (3, 5)
    )
    assert checked((("benchmark.md", b"", (0,)),))[1] == ()
    many_entries = (("benchmark_notes.md", b"", ()),) + tuple(
        (f"guides/{i:02d}/index.md", b"", (0,)) for i in range(24)
    )
    assert checked(many_entries)[1] == tuple((i, 0) for i in range(1, 25))

    # Exhausted pages return their unused edge budget to busier pages.
    repeated = (
        ("README.md", b"", (0, 2, 1) * 16_384),
        ("benchmark.md", b"", (0,)),
        ("notes.md", b"", ()),
    )
    assert checked(repeated) == (((2, 1), (0,), ()), ((0, 1),))

    n = 4096
    large = tuple(
        (
            f"{i:04d}/" + ("README.md" if i % 128 == 0 else "benchmark.md"),
            b"# Notes",
            (i, (i + 1) % n) + tuple((i + j) % n for j in range(1, 14)),
        )
        for i in range(n)
    )
    graph, requests = checked(large)
    for i, row in enumerate(graph):
        assert row == tuple((i + j) % n for j in range(1, 13))
    assert len(requests) == 1024
    assert {s for s, _ in requests} == set(range(0, 2048, 128))
    targets = {t for _, t in requests}
    assert len(targets) == 64 and {1, n - 1} <= targets
    assert all(t % 128 != 0 for t in targets)
    print("All documentation graph checks passed")


if __name__ == "__main__":
    main()
