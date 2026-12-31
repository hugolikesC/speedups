"""Checks on local toy pages only."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    values, windows = result
    assert type(values) is tuple and len(values) < 65_536
    assert all(type(v) is int and 1 <= v < 2**31 for v in values)
    assert type(windows) is tuple and 1 <= len(windows) <= 1_024
    for span in windows:
        assert type(span) is tuple and len(span) == 2
        left, right = span
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= len(values)
    assert len(set(windows)) == len(windows)
    return result


def check():
    assert checked((("empty.md", b"", ()),)) == ((), ((0, 0),))

    # Two different pages point to C. A and B tie after ignoring repeats
    # and self-links. The top heading covers the same span as the page.
    article = (
        "\ufeff# Overview\r\none two\r\n三\r\n\r\n"
        "## First\nfünf sechs\n```text\n### fake heading\n```\n"
        "### Steps\none\n\nfour words right here\n"
        "## Second\ncafé\u00a0fin\n~~~\nskipped words\n~~~"
    )
    docs = (
        ("A.md", b"A page", (0, 0, 1, 1, 1, 2)),
        ("Folder/B notes.md", "μέρα".encode(), (2,)),
        ("Folder/C.md", article.encode(), (2, 0, 0)),
        ("X.md", b"", ()),
    )
    assert checked(docs) == (
        (3, 2, 1, 4, 2, 2, 1),
        ((0, 5), (1, 4), (2, 4), (4, 5), (5, 6), (6, 7), (7, 7)),
    )

    fenced = b"intro\n````py\n```\nno match\n````\n## Topic\n#tag remains\n~~~\nhidden"
    assert checked((("fence.md", fenced, ()),)) == ((1, 2), ((0, 2), (1, 2)))

    pages = tuple((f"guide/{i:04d}.md", b"a b\n\nc", ((i + 1) % 3500,))
                  for i in range(3500))
    assert checked(pages) == ((2, 1) * 1024, tuple((2 * i, 2 * i + 2) for i in range(1024)))

    sections = b"## Topic\ntext\n" * 1025
    assert checked((("topics.md", sections, ()),)) == (
        (1,) * 1025, ((0, 1025),) + tuple((i, i + 1) for i in range(1023)),
    )

    long_page = b"p\n\n" * 65_534 + b"## End\none two\n\nthird"
    assert checked((("long.md", long_page, ()),)) == (
        (1,) * 65_534 + (2,), ((0, 65_535), (65_534, 65_535)),
    )


if __name__ == "__main__":
    check()
    print("All documentation window checks passed")
