"""Check reversed links and request selection using only invented documents."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2
    assert result == build(docs)
    graph, requests = result
    assert type(graph) is tuple and len(graph) == len(docs) <= 8192
    assert sum(map(len, graph)) <= 49_152
    for dest, row in enumerate(graph):
        assert type(row) is tuple and len(row) == len(set(row))
        for page in row:
            assert type(page) is int and 0 <= page < len(graph)
            assert page != dest and dest in docs[page][2]
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(requests) == len(set(requests))
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2 and pair[0] != pair[1]
        assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
    return result


if __name__ == "__main__":
    assert checked((("README.md", b"", ()),)) == (((),), ())
    small = (
        ("README.md", b"# Contents", (1, 1, 0)),
        ("guides/README.md", "# Résumé".encode(), (3, 2)),
        ("guides/intro.md", "# Introduction à la carte".encode(), (3,)),
        ("guides/tópico uno/ReadMe.md", "# Guía".encode(), (1,)),
        ("guides/tópico uno/a.md", b"Notes", (3,)),
        ("news.md", b"# News", (5,)),
    )
    graph, requests = checked(small)
    assert graph == ((), (0, 3), (1,), (1, 2, 4), (), ())
    assert requests == ((1, 0), (3, 1), (1, 2), (3, 2), (1, 3), (3, 0))
    assert checked((("intro.md", b" # Intro", (1,)), ("part/index.md", b"", ())))[1] == ((1, 0),)

    plain = (("intro.md", b"See section", (1,)), ("part/README.md", b"", ()))
    assert checked(plain) == (((), (0,)), ((1, 0),))

    n = 3001
    large = tuple((f"manual/{i:04d}/README.md", b"# Overview",
                   tuple((i + j) % n for j in range(1, 20))) for i in range(n))
    graph, requests = checked(large)
    assert len(requests) == 1024 and len({s for s, _ in requests}) == 1024
    assert requests[0][0] == 0 and requests[-1][0] == n - 1
    degrees = [0] * n
    for row in graph:
        for source in row:
            degrees[source] += 1
    rounds, extra = divmod(49_152, n)
    assert degrees == [rounds + 1] * extra + [rounds] * (n - extra)
