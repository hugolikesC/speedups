"""Validate construction using synthetic documents only."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def verify(docs):
    assert tuple(path for path, _, _ in docs) == tuple(sorted(d[0] for d in docs))
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    rows, requests = result
    assert type(rows) is tuple and len(rows) == len(docs) <= 65536
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    assert len(requests) == len(set(requests))
    for row, (_, body, links) in zip(rows, docs):
        assert type(row) is tuple and row == (len(body), len(links))
        assert all(type(x) is int and 0 <= x < 2**31 for x in row)

    cuts = (0, 1, 512, 1024, 2048, 4096, 8192, 16384, 2**31 - 1)
    spans = []
    for i, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int and -(2**31) <= x < 2**31 for x in request)
        left, right, lo, hi = request
        assert 0 <= left < right <= len(rows)
        if i % 8 == 0:
            spans.append((left, right))
        assert (left, right) == spans[-1]
        assert (lo, hi) == cuts[i % 8:i % 8 + 2]
    assert len(requests) == 8 * len(spans)
    assert spans[0] == (0, len(rows))
    return tuple(spans)


def main():
    assert verify((("empty.md", b"", ()),)) == ((0, 1),)
    small = (
        ("About.md", ("é" * 255 + "!").encode(), (1, 2)),
        ("docs-extra/a.md", b"x" * 511, (0,)),
        ("docs/a.md", ("é" * 256).encode(), (3, 3, 4)),
        ("docs/deep one/section/intro.md", ("水" * 341 + "!").encode(), (5, 0)),
        ("docs/deep one/section/β.md", b"", ()),
        ("docs/z.md", b"z" * 16384, (2,)),
        ("z.md", b"last", (1, 4)),
    )
    assert verify(small) == ((0, 7), (2, 6), (3, 5))

    n = 4013
    # The last topic is the largest and straddles two pages.
    large = tuple(
        (
            f"topic {min(i // 5, 799):04d}/page{i:04d}.md",
            b"line\n" * (i % 11),
            ((i + 1) % n,) if i % 11 else (),
        )
        for i in range(n)
    )
    spans = verify(large)
    pages = tuple((i, min(n, i + 50)) for i in range(0, n, 50))
    assert len(spans) == 128
    assert spans[1:1 + len(pages)] == pages
    folders = spans[1 + len(pages):]
    assert folders[0] == (3995, n)
    assert folders[1:] == tuple((5 * i, 5 * i + 5) for i in range(len(folders) - 1))
    print("All synthetic document checks passed")


if __name__ == "__main__":
    main()
