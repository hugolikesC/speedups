"""Check layout requests on self-contained Markdown examples."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    pair = build(docs)
    assert pair == build(docs)
    assert type(pair) is tuple and len(pair) == 2
    values, queries = pair
    assert type(values) is tuple and len(values) < 65536
    assert all(type(x) is int and 1 <= x < 2**31 for x in values)
    assert type(queries) is tuple and 1 <= len(queries) <= 1024
    assert queries[0] == (0, len(values))
    assert len(set(queries)) == len(queries)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        left, right = query
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= len(values)
    return pair


def main():
    empty = (("README.md", b"", ()),)
    assert checked(empty) == ((), ((0, 0),))

    # The second benchmark file has two distinct incoming links.
    docs = (
        ("Index page.md", "| Ça |\n|---|\n".encode(), (1, 1, 1, 1, 2)),
        ("benchmarks/a.md", (
            "Tâche \\| option | 秒\n:---|---:\nA|B\n\n"
            "|x|y|z|\n|:-:|:-:|:-:|\n"
        ).encode(), (0, 1, 1, 2, 2)),
        ("benchmarks/b.md", (
            "~~~md\nA|B\n-|-\n~~~\n\n"
            "名 | 件 | 日 | 量\n---|---|---|---\n"
        ).encode(), (2,)),
        ("misc/notes.md", b"A|B\n-|-|-\n\n    C|D\n    -|-\n", (0,)),
    )
    assert checked(docs) == ((4, 2, 3, 1), ((0, 4), (0, 1), (1, 3), (3, 4)))

    fenced = b"\x60" * 4 + b"md\nA|B\n-|-\n" + b"\x60" * 3 + b"\nA|B\n-|-\n"
    fenced += b"\x60" * 4 + b"\n"
    body = b"X|Y\n-|-\n1|2\n-|-\n\n"
    assert checked((("Guide.md", fenced + body * 11, ()),)) == (
        (2,) * 11, ((0, 11), (0, 8), (1, 9), (2, 10), (3, 11)),
    )

    # More tables than fit in the queue. Both ends must still get a window.
    page = b"A|B\n-|-\n\n" * 22
    many = tuple((f"guides/{i:04}.md", page, ((i + 1) % 3000,)) for i in range(3000))
    values, queries = checked(many)
    assert values == (2,) * 65535
    assert len(queries) == 1024
    assert queries[1] == (0, 22) and queries[512] == (511 * 22, 512 * 22)
    assert queries[513] == (0, 8) and queries[-1] == (65527, 65535)
    print("OK")


if __name__ == "__main__":
    main()
