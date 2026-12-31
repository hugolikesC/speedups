"""Check the graph and audit requests on synthetic documentation only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    data = build(docs)
    assert data == build(docs)
    assert type(data) is tuple and len(data) == 2
    graph, requests = data
    size = len(docs)
    assert type(graph) is tuple and len(graph) == size <= 8192
    assert sum(map(len, graph)) <= 49_152
    for row in graph:
        assert type(row) is tuple
        assert all(type(t) is int and 0 <= t < size for t in row)
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < size for v in pair)
        assert pair[0] != pair[1]
    return data


def small():
    assert checked((("README.md", b"", ()),)) == (((),), ())
    docs = (
        ("README.md", b"# Start", (0, 4, 4)),
        ("guide book.md", "概要".encode(), (0,)),
        ("guide book/A.md", "Café".encode(), (3, 3)),
        ("guide book/Start.md", "入門".encode(), (1, 2)),
        ("guide book/sub/INDEX.md", "Übersicht".encode(), (1,)),
        ("guide book/sub/README.md", b" \n", ()),
        ("guide book/sub/é.md", "Résumé".encode(), (5,)),
        ("loose.md", b"", ()),
    )
    graph, requests = checked(docs)
    assert graph == tuple(doc[2] for doc in docs)
    # Page 2 has a route through 3 and 1. Page 6 points only to a dead end.
    assert requests == ((1, 0), (2, 1), (2, 0), (3, 1), (3, 0),
                        (4, 1), (4, 0), (5, 4), (5, 1), (5, 0),
                        (6, 4), (6, 1), (6, 0), (7, 0))
    assert checked((("a.md", b"a", (1,)), ("b.md", b"b", ())))[1] == ()


def large():
    docs = []
    for i in range(4097):
        path = f"page{i:04d}.md" if i else "README.md"
        near = tuple(1 + (i + j) % 4096 for j in range(12))
        # A self-link, a repeated link and finally a link to the root index.
        docs.append((path, b"x", (i, near[0]) + near + (0,)))
    graph, requests = checked(tuple(docs))
    assert requests == tuple((i, 0) for i in range(3, 4097, 4))
    assert sum(map(len, graph)) == 49_152
    rounds, extra = divmod(49_152, len(docs))
    for i, row in enumerate(graph):
        assert row == docs[i][2][2:2 + rounds + (i < extra)]
        assert 0 not in row  # The cap removed every edge into the root.


if __name__ == "__main__":
    small()
    large()
    print("Passed empty, nested, index-free and over-budget corpus checks.")
