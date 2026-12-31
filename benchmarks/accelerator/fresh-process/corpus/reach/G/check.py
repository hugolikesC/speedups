"""Check input preservation, navigation targets and clipping on toy documents."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def verify(docs, target):
    result = build(docs)
    assert result == build(docs)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == len(docs) <= 8192
    assert sum(map(len, graph)) <= 49_152
    for i, row in enumerate(graph):
        assert type(row) is tuple
        assert all(type(v) is int and 0 <= v < len(docs) for v in row)
        assert set(row).issubset(docs[i][2])
    assert type(requests) is tuple
    assert len(requests) == min(1024, max(1, len(docs) - 1))
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int and 0 <= v < len(docs) for v in pair)
        assert pair[1] == target
        assert pair[0] != target or len(docs) == 1
    assert len(set(requests)) == len(requests)
    return result


def main():
    assert verify((("README.md", b"", ()),), 0) == (((),), ((0, 0),))
    docs = (
        ("Guide/First steps.md", "Départ".encode(), (1, 1, 0)),
        ("Guide/README.md", "戻る".encode(), (0, 3)),
        ("Notes.md", b"", ()),
        ("README.md", b"Welcome", (1,)),
        ("readme.md", b"Alternate", (3,)),
    )
    graph, requests = verify(docs, 3)
    assert graph == tuple(d[2] for d in docs)
    assert requests == ((0, 3), (1, 3), (2, 3), (4, 3))
    verify((("A.md", b"", ()), ("index.md", b"", (0,))), 1)

    # Four files per block, with a tie between the last two in each.
    pages = tuple((f"topics/{i:04d}.md", b"x" * min(i % 4, 2), (i + 1, 0))
                  for i in range(4096))
    docs = (("README.md", b"", ()),) + pages
    graph, requests = verify(docs, 0)
    assert requests == tuple((i, 0) for i in range(3, 4097, 4))
    assert graph == tuple(d[2] for d in docs)

    repeated = tuple((p, body, links * 7) for p, body, links in docs)
    compact, same_requests = verify(repeated, 0)
    assert compact == ((),) + ((0,),) * 4096 and same_requests == requests

    # A dense miniature with two short lists exercises actual clipping.
    links = tuple(range(258))
    dense = (("README.md", b"", (1,)), ("a.md", b"", (2,))) + tuple(
        (f"b/{i:03d}.md", b"", links) for i in range(2, 258)
    )
    graph, _ = verify(dense, 0)
    assert sum(map(len, graph)) == 49_152 and graph[:2] == ((1,), (2,))
    assert graph[128] == tuple(range(96)) + tuple(range(162, 258))
    assert all(i not in row for i, row in enumerate(graph))
    print("Passed navigation workload checks.")


if __name__ == "__main__":
    main()
