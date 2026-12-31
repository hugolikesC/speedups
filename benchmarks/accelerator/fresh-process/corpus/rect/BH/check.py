"""Check synthetic documentation fixtures without accessing a real corpus."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


MAX = (1 << 31) - 1
BANDS = ((0, 1), (1, 50), (50, 200), (200, MAX))


def checked(docs):
    output = build(docs)
    assert type(output) is tuple and len(output) == 2
    assert output == build(docs)
    rows, queries = output
    assert type(rows) is tuple and len(rows) == len(docs) <= 65536
    for row, (_, body, _) in zip(rows, docs):
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and 0 <= x <= MAX for x in row)
        assert row[0] < MAX and row[1] == min(MAX, len(body))
    assert type(queries) is tuple and 0 < len(queries) <= 1024
    assert len(queries) % 4 == 0 and len(set(queries)) == len(queries)
    for query in queries:
        assert type(query) is tuple and len(query) == 4
        assert all(type(x) is int and 0 <= x <= MAX for x in query)
        left, right, lo, hi = query
        assert left < right <= len(rows) and lo < hi
    spans = tuple(q[:2] for q in queries[::4])
    assert queries == tuple((*span, *band) for span in spans for band in BANDS)
    return rows, spans


def main():
    assert checked((("Empty.md", b"", ()),)) == (((0, 0),), ((0, 1),))
    docs = (
        ("A.md", b"root", (0,)),
        ("guide copy/a.md", "café....".encode(), (1, 2, 2)),
        ("guide/a.md", "éééé".encode(), (3, 3)),
        ("guide/part/b.md", b"b", (2, 4, 5, 3)),
        ("guide/part/single/c.md", "π".encode(), (0,)),
        ("guidebook/index.md", b"", ()),
    )
    rows, spans = checked(docs)
    # Six distinct source-target pairs and 24 bytes.
    assert rows == ((0, 4), (44, 9), (50, 8), (1200, 1), (200, 2), (0, 0))
    assert spans == ((0, 6), (2, 5), (3, 5), (1, 2), (4, 5), (5, 6))

    # One chain of folders has just one distinct span.
    flat = (("lib/api/en/a.md", b"abc", ()), ("lib/api/en/b.md", b"xyz", ()))
    assert checked(flat) == (((0, 3), (0, 3)), ((0, 2),))

    # A positive density below one percent must stay out of the zero band.
    dense = tuple((f"B{i:02d}.md", b"x", tuple(range(12))) for i in range(11))
    rows, _ = checked((("A.md", b"x" * 4096, (1,)),) + dense)
    assert rows[0] == (1, 4096)

    # Reuse a small immutable body to reach the upper key cap.
    body = b"x" * 8192
    quiet = tuple((f"B{i:04d}.md", body, ()) for i in range(3000))
    rows, _ = checked((("A.md", b"x", (1,)),) + quiet)
    assert rows[0] == (MAX - 1, 1)

    docs = tuple(
        (f"packages/{i // 64:02d}/module {i // 4:04d}/p{i % 4}.md",
         b"Guide " * (1 + i % 9), ((i + 1) % 4096, i // 4 * 4))
        for i in range(4096)
    )
    _, spans = checked(docs)
    wide = tuple((i, i + 64) for i in range(0, 4096, 64))
    narrow = tuple((i, i + 4) for i in range(0, 191 * 4, 4))
    assert spans == ((0, 4096),) + wide + narrow
    print("Documentation fixtures passed all shape, density and subtree checks")


if __name__ == "__main__":
    main()
