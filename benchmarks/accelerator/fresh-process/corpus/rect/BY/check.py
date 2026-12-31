"""Small deterministic checks using only synthetic Markdown."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert result == build(docs)
    assert type(result) is tuple and len(result) == 2
    rows, requests = result
    assert type(rows) is tuple and len(rows) <= 64000
    assert type(requests) is tuple and 4 <= len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for record in rows + requests:
        assert type(record) is tuple
        assert all(type(x) is int and -(2**31) <= x < 2**31 for x in record)
    for length, words in rows:
        assert 1 <= words <= length < 2147483647
    for left, right, lo, hi in requests:
        assert 0 <= left <= right <= len(rows) and lo < hi
    spans = tuple(q[:2] for q in requests[::4])
    assert spans[0] == (0, len(rows))
    bands = ((0, 161), (161, 401), (401, 801), (801, 2147483647))
    assert requests == tuple(span + band for span in spans for band in bands)
    return rows, spans


def main():
    assert checked((("empty.md", b"", ()),)) == ((), ((0, 0),))
    tied = b"intro\r# Page\rnext\r\r~~~txt\rstrip this"
    rows, spans = checked((("draft.md", tied, ()),))
    assert rows == ((5, 1), (4, 1)) and spans == ((0, 2), (0, 1))
    alpha = (
        "\ufeff# Intro\r\nCafé 世界\r\n next  \r\n\r\nx\r\n## After\r\n"
        "~~~sql\r\nskip me\r\n~~~\r\nfin"
    )
    beta = "# Beta\ncat\n````md\n### fake\n```\nstill code\n````\nFin 📘"
    docs = (
        ("Home.md", b"Root note", (0, 0, 0, 0, 1, 2, 2, 2, 2)),
        ("More help/alpha.md", alpha.encode(), (2,)),
        ("More help/beta.md", beta.encode(), (1,)),
        ("More help/nested/page.md", b"solo", (1,)),
    )
    rows, spans = checked(docs)
    assert rows == ((9, 2), (12, 3), (1, 1), (3, 1), (3, 1), (5, 2), (4, 1))
    assert spans == ((0, 7), (1, 6), (1, 4), (1, 3), (4, 6), (0, 1), (6, 7))

    lengths = (160, 161, 400, 401, 800, 801)
    content = b"\n\n".join(b"a " + b"z" * (n - 2) for n in lengths)
    rows, spans = checked((("bands.md", content, ()),))
    assert rows == tuple((n, 2) for n in lengths) and spans == ((0, 6),)

    # The most linked page sorts last by path but gets a thirteenth block.
    content = b"a\n\n" * 12 + b"zz zz\n\nlong"
    large = tuple(
        (f"area {i // 100:02d}/note {i:04d}.md", content, (4999,))
        for i in range(5000)
    )
    rows, spans = checked(large)
    assert len(rows) == 64000 and len(spans) == 256
    assert rows.count((1, 1)) == 60000 and rows.count((5, 2)) == 4000
    assert rows[-1] == (5, 2)
    assert spans[1:3] == ((62799, 64000), (63987, 64000))
    print("Paragraph rows and reporting spans passed all checks.")


if __name__ == "__main__":
    main()
