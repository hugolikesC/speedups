"""Small synthetic fixtures for the Markdown index builder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and build(docs) == result
    data, requests = result
    assert type(data) is bytes and len(data) <= 131072
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    window, used = (0, 0), 0
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        l, r, word = request
        assert type(l) is int and type(r) is int and 0 <= l < r <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
        if (l, r) != window:
            assert l == window[1] and r - l <= 512 and data[r - 1] == 10
            window, used = (l, r), 0
        used += 1
        assert used <= 8
    assert window[1] == len(data)
    return result


def main():
    assert checked((("one.md", b"", ()),)) == (b"", ())
    docs = (
        ("A B.md", "[a](manual/caf%C3%A9.md) [x](#local) [b](manual/café.md#tea)".encode(), (1, 1)),
        ("manual/café.md", b"[email](mailto:test@example.invalid)\n[home]: ../A%20B.md\r\n[help](guide.md)", (0, 2)),
        ("manual/guide.md", b"No local links.", ()),
    )
    first = "manual/caf%C3%A9.md\nmanual/café.md#tea\n".encode()
    second = b"../A%20B.md\nguide.md\n"
    m, n = len(first), len(first + second)
    assert checked(docs) == (first + second, (
        (0, m, "manual/café.md".encode()), (0, m, b"manual/caf%C3%A9.md"),
        (m, n, b"../A B.md"), (m, n, b"../A%20B.md"), (m, n, b"guide.md"),
    ))

    names = ("b" * 61 + ".md", "c" * 62 + ".md")
    body = b" ".join(b"[x](" + name.encode() + b")" for name in names)
    links = (("a.md", body, (1, 2)), (names[0], b"", ()), (names[1], b"", ()))
    data, queries = checked(links)
    assert queries == ((0, len(data), names[0].encode()),)

    paths = tuple(f"file{i}.md" for i in range(9))
    body = b" ".join(f"[x]({p})".encode() for p in paths)
    docs = (("a.md", body, tuple(range(1, 10))),) + tuple((p, b"", ()) for p in paths)
    assert tuple(q[2] for q in checked(docs)[1]) == tuple(p.encode() for p in paths[:8])

    docs = tuple((f"pages/{i:04}.md", f"[next]({i+1:04}.md)".encode(), (i + 1,))
                 for i in range(3000)) + (("pages/3000.md", b"", ()),)
    data, queries = checked(docs)
    assert len(queries) == 1024 and queries[-1][2] == b"1024.md"

    pages = tuple((f"d{i:03}/page.md", b"[self](page.md)\n" * 65, (i,)) for i in range(260))
    data, queries = checked(pages)
    assert len(data) == 131072 and len(queries) == 256
    print("OK")


if __name__ == "__main__":
    main()
