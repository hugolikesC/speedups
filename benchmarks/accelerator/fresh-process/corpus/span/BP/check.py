"""Exercise document parsing, packet boundaries and request selection."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import build


def validate(docs):
    output = build(docs)
    assert type(output) is tuple and len(output) == 2
    assert output == build(docs)
    values, requests = output
    assert type(values) is tuple and len(values) == len(docs) < 65536
    assert all(type(x) is int and 0 <= x < 2**31 for x in values)
    assert type(requests) is tuple and 1 <= len(requests) <= 1024
    assert requests[0] == (0, len(docs))
    assert len(requests) == len(set(requests))
    for query in requests:
        assert type(query) is tuple and len(query) == 2
        left, right = query
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= len(docs)
    return output


def check():
    assert validate((("empty.md", b"", ()),)) == ((0,), ((0, 1),))

    docs = (
        ("README.md", b"", (5, 4, 2, 1, 1)),
        ("api notes/a.md", "Intro\r\n```py\r\nprint('☕')\r\n\r\n```\r\n".encode(), (5, 2, 4, 3)),
        ("api notes/b.md", b"   ~~~~js\nx\n~~~\n    ~~~~\n   ~~~~~  \t\n", (0, 3)),
        ("api notes/ref/a.md", b"````\n```\n`a`\n````\n~~~\nend", ()),
        ("api notes/ref/b.md", b"```bad`info\ntext\n    ~~~\ntext", ()),
        ("β.md", "~~~ shell\nα\n~~~".encode(), ()),
    )
    values, requests = validate(docs)
    assert values == (0, 2, 3, 3, 0, 1)
    assert requests == ((0, 6), (1, 5), (2, 6), (1, 3), (3, 5), (4, 6))

    flat = tuple((f"page {i:02d}.md", b"text", ()) for i in range(11))
    assert validate(flat)[1] == ((0, 11), (0, 10), (10, 11))

    n = 4097
    many = tuple(
        (f"area {i // 2:04d}/{i:04d}.md", b"```\n" + b"x\n" * (i % 5) + b"```\n",
         tuple(range(i + 1, min(i + 4, n))))
        for i in range(n)
    )
    values, requests = validate(many)
    assert values == tuple(i % 5 for i in range(n))
    packets = tuple((i, min(n, i + 10)) for i in range(0, n, 10))
    # All remaining slots go to runs of three pages before any two-page folders.
    runs = tuple((i, i + 3) for i in range(1, 1024 - len(packets)))
    assert len(requests) == 1024 and requests == ((0, n),) + packets + runs


if __name__ == "__main__":
    check()
    print("All toy corpus checks passed.")
