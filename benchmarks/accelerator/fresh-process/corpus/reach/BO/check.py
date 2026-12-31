"""Check the shape and local link relationships on toy documents."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def check(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    graph, requests = result
    n = len(docs)
    assert type(graph) is tuple and len(graph) == n <= 8192
    assert sum(map(len, graph)) <= 49152
    neighbors = [set() for _ in graph]
    for i, links in enumerate(graph):
        assert type(links) is tuple and len(links) == len(set(links))
        unique = tuple(dict.fromkeys(j for j in docs[i][2] if j != i))
        assert links == unique[:len(links)]
        for j in links:
            assert type(j) is int and 0 <= j < n and j != i
            neighbors[i].add(j)
            neighbors[j].add(i)

    assert type(requests) is tuple and len(requests) <= 1024
    assert len(requests) == len(set(requests)) and len(requests) % 2 == 0
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int and 0 <= x < n for x in pair)
        s, t = pair
        assert s != t and t not in neighbors[s] and neighbors[s] & neighbors[t]
        assert docs[s][1].strip() and docs[t][1].strip()
    assert all(s < t and back == (t, s)
               for (s, t), back in zip(requests[::2], requests[1::2]))
    return graph, requests


def examples():
    assert check((("Empty.md", b"", ()),)) == (((),), ())
    docs = (
        ("A.md", b"Introduction", (0, 1, 1)),
        ("Guide A/Intro.md", "Café".encode(), (2, 3, 1, 2, 5)),
        ("Guide A/Next page.md", "文書".encode(), (4,)),
        ("Guide A/Side.md", b"See next page", (2,)),
        ("Topic.md", b"Topic", ()),
        ("Z.md", b"  \n", ()),
    )
    graph, requests = check(docs)
    assert graph == ((1,), (2, 3, 5), (4,), (2,), (), ())
    assert requests == ((0, 2), (2, 0), (1, 4), (4, 1), (3, 4), (4, 3))

    for rows, expected in (
        (((1, 2), (), ()), ((1, 2), (2, 1))),
        (((2,), (2,), ()), ((0, 1), (1, 0))),
        (((1,), (2,), (0,)), ()),
        (((1, 2), (4,), (3, 4), (), ()),
         ((0, 3), (3, 0), (1, 2), (2, 1), (3, 4), (4, 3))),
    ):
        pages = tuple((f"{i}.md", b"Page", row) for i, row in enumerate(rows))
        assert check(pages)[1] == expected


def large():
    n = 3200
    docs = tuple(
        (f"Notes/Page {i:04}.md", b"Related topics",
         tuple((i + j) % n for j in range(1, 19)))
        for i in range(n)
    )
    graph, requests = check(docs)
    base, extra = divmod(49152, n)
    assert all(len(row) == (base + 1 if i < extra else base)
               for i, row in enumerate(graph))
    assert len(requests) == 1024
    assert requests[0][0] == 0 and requests[-2][0] > n * 3 // 4


if __name__ == "__main__":
    examples()
    large()
    print("Documentation graph checks passed.")
