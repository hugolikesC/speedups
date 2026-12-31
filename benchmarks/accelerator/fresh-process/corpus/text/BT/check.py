"""Exercise document ranking, byte offsets and both workload limits."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    output = build(docs)
    assert type(output) is tuple and len(output) == 2
    assert output == build(docs)
    data, requests = output
    assert type(data) is bytes and len(data) < 131072
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
    return output


def main():
    assert checked((("Blank.md", b"", ()),)) == (b"", ())

    before = "# Café\n".encode() + b"x" * 300 + b" ERROR\n"
    after = "## 注意\nDo NOT skip this.\n".encode() + b"y" * 300
    guide = before + after
    docs = (
        ("A.md", b"Issue index", (1, 1, 1, 2)),
        ("How to/Extra.md", b"Other failures", (2,)),
        ("How to/Guide.md", guide, (2,)),
    )
    data, requests = checked(docs)
    assert data == b"\n".join((guide.lower(), b"issue index", b"other failures"))
    start, end = len(before) - 256, len(before) + 256
    assert (start, end, b"error") in requests
    assert (start, end, b"do not") in requests
    assert b"error\n## " in data[start:end] and b"do not" in data[start:end]
    second = len(guide) + 1
    third = second + len(b"issue index\n")
    assert (second, third - 1, b"issue") in requests
    assert (third, len(data), b"fail") in requests
    assert all(r < second or second <= l <= r < third or third <= l for l, r, _ in requests)

    small = tuple(
        (f"area {i // 125:02}/note {i:04}.md", f"Warning {i}".encode(), ((i + 1) % 4000,))
        for i in range(4000)
    )
    data, requests = checked(small)
    assert data == b"\n".join(f"warning {i}".encode() for i in range(0, 4000, 125))
    assert len(requests) == 32 * 8

    long_page = b"# Intro\n" + b"## Issue\nOnly if needed.\n" * 6000
    data, requests = checked((("Long.md", long_page, ()),))
    assert data == long_page[:131071].lower()
    assert (0, len(data), b"only if") in requests and len(requests) == 1024
    print("All toy corpus checks passed")


if __name__ == "__main__":
    main()
