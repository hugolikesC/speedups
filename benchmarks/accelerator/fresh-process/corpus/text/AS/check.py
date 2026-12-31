"""Validate byte windows, document priority and section selection on toy files."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2
    assert result == build(docs)
    data, requests = result
    assert type(data) is bytes and len(data) <= 131072
    data.decode("utf-8")
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
    return result


def check():
    assert checked((("Empty.md", b"", ()),)) == (b"", ())

    plain = "Vérifier [la page](guide/Intro.md)".encode()
    head = "## **Été** `π`\r\n".encode()
    body = b"````py\r\n# hidden\r\n```\r\n## still hidden\r\n`````\r\n[x](More.md)"
    intro = b"preamble\n# First\na\n" + head + body + b"\r\n### Last\nz"
    title = b"# More\n"
    sample = b"   ~~~txt\n# hidden\n  ~~~~ \n***"
    docs = (
        ("A note.md", plain, (0, 1, 1, 1, 2)),
        ("guide/Intro.md", intro, (1, 2)),
        ("guide/More.md", title + sample, ()),
    )
    data, requests = checked(docs)
    inline = (b"`", b"**", b"](")
    full = inline + (b"```", b"~~~")
    spans = (
        (title, inline), (sample, full), (head, inline),
        (body + b"\r\n", full), (plain, full),
    )
    assert data == b"".join(part for part, _ in spans)
    assert tuple((data[l:r], word) for l, r, word in requests) == tuple(
        (part, word) for part, words in spans for word in words
    )

    prefix = b"# H\n" + b"x" * 1019
    data, requests = checked((("Clip.md", prefix + "🍞".encode(), ()),))
    assert data == prefix and requests[-1][1] == 1023
    assert checked((("Tie.md", b"# A\nx\n# B\ny\n", ()),))[0] == b"# A\nx\n"
    assert checked((("Title.md", b"# Solo", ()),))[1] == tuple((0, 6, w) for w in inline)

    # A triple delimiter formed at a document boundary is outside both ranges.
    data, requests = checked((("a.md", b"x``", ()), ("b.md", b"`y", ())))
    assert data == b"x```y"
    assert tuple((l, r) for l, r, word in requests if word == b"```") == ((0, 3), (3, 5))
    unfinished = b"# Setup\n```py\n~~~\n# hidden\n## hidden again"
    assert checked((("Open.md", unfinished, ()),))[0] == unfinished

    n = 3500
    docs = tuple(
        (f"notes/{i:04d}.md", f"# Page {i:04d}\n***".encode(), (n - 1, (i + 1) % n))
        for i in range(n)
    )
    data, requests = checked(docs)
    assert data == docs[-1][1] + b"".join(doc[1] for doc in docs[:127])
    assert len(requests) == 1024
    width = len(docs[0][1])
    assert all(l // width == (r - 1) // width for l, r, _ in requests)

    long_page = b"# Example\n" + b"x" * 1100
    docs = tuple((f"{i:03d}.md", long_page, ()) for i in range(128))
    data, requests = checked(docs)
    assert data == long_page[:1024] * 128 and len(requests) == 1024


if __name__ == "__main__":
    check()
    print("All documentation workload checks passed")
