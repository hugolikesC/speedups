"""Check graph and request construction on local toy documents."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2
    assert result == build(docs)
    graph, requests = result
    assert type(graph) is tuple and len(graph) == len(docs) <= 8192
    assert sum(map(len, graph)) <= 49_152
    for row in graph:
        assert type(row) is tuple
        assert all(type(t) is int and 0 <= t < len(graph) for t in row)
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests) and len(requests) % 2 == 0
    for i, pair in enumerate(requests):
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(t) is int and 0 <= t < len(graph) for t in pair)
        assert pair[0] != pair[1] and pair[::-1] == requests[i ^ 1]
    return result


def main():
    assert checked((("empty.md", b"", ()),)) == (((),), ())
    docs = (
        ("A.md", b"Start", (1, 1, 0)),
        ("Guides/A/README.md", "Résumé".encode(), (2,)),
        ("Guides/A/X start.md", b"Next", (3, 1)),
        ("Guides/A/blank.md", b" \n\t", (4,)),
        ("Guides/B/README.md", "導入".encode(), (1, 5)),
        ("Guides/B/β.md", b"End", (4,)),
        ("Z.md", b"Index", ()),
    )
    graph, requests = checked(docs)
    assert graph == tuple(row[2] for row in docs)
    assert requests[::2] == ((1, 2), (4, 5), (0, 6), (1, 4), (0, 1), (2, 4), (5, 6))

    repeated = (
        ("a.md", b"One", (1,) * 49_152 + (0, 2)),
        ("b.md", b"Two", (0,)),
        ("c.md", b"Three", ()),
    )
    assert checked(repeated)[0] == ((1, 2), (0,), ())

    n = 4000
    many = tuple(
        (f"tour/{i // 5:04d}/{i % 5}.md", b"step",
         (i, (i + 1) % n) + tuple((i + j) % n for j in range(1, 15)))
        for i in range(n)
    )
    graph, requests = checked(many)
    rounds, extra = divmod(49_152, n)
    for i, row in enumerate(graph):
        width = rounds + (i < extra)
        assert row == tuple((i + j) % n for j in range(1, width + 1))
    assert len(requests) == 1024
    assert all(a // 5 == b // 5 and b == a + 1 for a, b in requests[:512:2])
    assert all(b == a + 5 for a, b in requests[512::2])
    print("All navigation checks passed.")


if __name__ == "__main__":
    main()
