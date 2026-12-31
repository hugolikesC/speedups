"""Check the input builder on synthetic Markdown collections."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    job = build(docs)
    assert job == build(docs)
    assert type(job) is tuple and len(job) == 2
    data, requests = job
    assert type(data) is bytes and len(data) <= 131_072
    assert type(requests) is tuple and len(requests) <= 1024
    terms = (b"baseline", b"median", b"compared", b"versus",
             b"faster", b"slower", b"speedup", b"\xc3\x97")
    assert len(requests) % len(terms) == 0
    end = 0
    pages = []
    for i, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 3
        l, r, word = request
        assert type(l) is int and type(r) is int and 0 <= l < r <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert word == terms[i % len(terms)]
        if i % len(terms) == 0:
            assert l == end
            start, end = l, r
            pages.append(data[l:r])
            pages[-1].decode("utf-8")
        assert (l, r) == (start, end)
    assert end == len(data) and len(set(requests)) == len(requests)
    return tuple(pages)


def main():
    assert checked((("empty.md", b"", ()),)) == ()
    docs = (
        ("a/First note.md", "Écart × 2".encode(), (1,)),
        ("a/Results.md", b"MEDIAN 42", (1, 2, 0)),
        ("a/blank.md", b"", ()),
        ("guide.md", "Faster 方法".encode(), (0,)),
    )
    assert checked(docs) == (b"median 42", "Écart × 2".encode(), "faster 方法".encode())
    assert checked((("a.md", b"Fas", ()), ("b.md", b"TER", ()))) == (b"fas", b"ter")

    # The byte budget ends inside a three-byte character.
    body = b"A" * 127_999 + "€".encode()
    assert checked((("notes.md", body, ()),)) == (b"a" * 127_999,)

    docs = tuple(
        (f"{i:04d}/" + ("Timing.md" if i % 50 == 2 else "guide.md"),
         f"Page {i} ×".encode(), (2, 51, 7, 7) if i == 2 else ())
        for i in range(3200)
    )
    pages = checked(docs)
    assert len(pages) == 128
    # Skip self and cross-band links. The following band uses adjacency.
    assert pages[:4] == tuple(docs[i][1].lower() for i in (2, 7, 52, 53))
    print("All document selection, query and boundary checks passed.")


if __name__ == "__main__":
    main()
