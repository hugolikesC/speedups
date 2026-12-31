"""Exercise the extractor on synthetic Markdown only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    batch = build(docs)
    assert type(batch) is tuple and len(batch) == 2 and batch == build(docs)
    rows, requests = batch
    assert type(rows) is tuple and len(rows) < 65_536
    assert type(requests) is tuple and len(requests) <= 1024
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int for x in row)
        assert 0 <= row[1] <= row[0] < 2**31 - 1
    for request in requests:
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int for x in request)
        l, r, lo, hi = request
        assert 0 <= l < r <= len(rows) and -(2**31) <= lo < hi < 2**31
    assert len(set(requests)) == len(requests)
    windows = tuple((l, r) for l, r, _, _ in requests[::4])
    bands = ((0, 81), (81, 101), (101, 121), (121, 2**31 - 1))
    assert requests == tuple((*window, *band) for window in windows for band in bands)
    return rows, windows


def check():
    assert checked((("empty.md", b"", ()),)) == ((), ())
    invalid = b"````md\nh|k\n-|-\n```\nh|k\n-|-\n````\na|b\n-|-|-\n"
    assert checked((("examples.md", invalid, ()),)) == ((), ())
    guide = (
        "~~~~example\nx|y\n-|-\n~~~~\n"
        "| α | β |\n|:-|--:|\n|é\t|中|\n\n"
        "C\\|D | X\n--- | ---\nA | B\n"
    )
    docs = (
        ("A.md", "A | B\n- | -\nÉ | 正\n".encode(), (0, 1, 1, 1, 2)),
        ("guides/one file.md", guide.encode(), (2,)),
        ("guides/other.md", "é|π\n:-|-:\n猫|β\n".encode(), ()),
    )
    rows, windows = checked(docs)
    assert rows == ((3, 3), (3, 3), (9, 5), (7, 5), (8, 6), (5, 3), (5, 3), (5, 3))
    assert windows == ((0, 8), (0, 2), (2, 6), (6, 8), (2, 4), (4, 6))

    widths = (80, 81, 100, 101, 120, 121) * 7
    body = b"".join(b"|" + b"x" * (w - 2) + b"|\n" for w in widths)
    rows, windows = checked((("wide.md", b"|h|\n|---|\n" + body, ()),))
    assert rows[1:] == tuple((w, w) for w in widths)
    assert windows == ((0, 43), (0, 40), (40, 43))

    content = b"h|k\n-|-\n" + b"x|y\n" * 21
    many = tuple((f"docs/{i:04}.md", content, ((i + 1) % 3000,)) for i in range(3000))
    rows, windows = checked(many)
    assert len(rows) == 65_535 and len(windows) == 256
    assert windows[:2] == ((0, 65_535), (0, 22))


if __name__ == "__main__":
    check()
    print("Toy corpus checks passed.")
