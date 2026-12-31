"""Toy documents only. No corpus files are opened."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    assert tuple(sorted(docs)) == docs
    pair = build(docs)
    assert type(pair) is tuple and len(pair) == 2
    assert pair == build(docs)
    values, requests = pair
    assert type(values) is tuple and len(values) == len(docs) <= 5000
    assert all(type(x) is int and 0 <= x < len(docs) for x in values)
    assert type(requests) is tuple and 1 <= len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    assert requests[0] == (0, len(values))
    for span in requests:
        assert type(span) is tuple and len(span) == 2
        left, right = span
        assert type(left) is type(right) is int
        assert 0 <= left < right <= len(values)
    return pair


def main():
    assert checked((("empty.md", b"", ()),)) == ((0,), ((0, 1),))
    deep = "nested/" * 1200 + "file.md"
    assert checked(((deep, b"note", (0,)),)) == ((0,), ((0, 1),))

    text = "café 日本語".encode("utf-8")
    docs = (
        ("a.md", text, (0, 1, 1, 5)),
        ("guide-2/tips.md", text, (1,)),
        ("guide/a.md", text, (3,)),
        ("guide/sub area/猫.md", text, (5, 2, 6, 7)),
        ("guide/z.md", text, (0, 1, 2, 2)),
        ("lib/inner/ref.md", text, (0, 3)),
        ("lib/other/tags.md", text, (6, 7, 0, 1, 2, 3)),
        ("z.md", b"", ()),
    )
    assert checked(docs) == (
        (2, 0, 1, 3, 4, 0, 2, 5),
        ((0, 8), (2, 5), (0, 2), (2, 4), (6, 8), (4, 5), (5, 6), (6, 7), (7, 8)),
    )

    flat = tuple((f"{i:04}.md", text, (i, i, (i + 1) % 5000)) for i in range(5000))
    values, requests = checked(flat)
    assert values == (1,) * 5000
    assert requests == ((0, 5000),) + tuple((32*i, 32*i + 32) for i in range(156)) + ((4992, 5000),)

    tree = tuple(
        (f"area {i//64:02}/topic {i//2%32:02}/{i%2}.md", text, () if i % 2 == 0 else (i - 1,))
        for i in range(4096)
    )
    values, requests = checked(tree)
    assert values == (0, 1) * 2048
    assert len(requests) == 1024
    assert requests[1:65] == tuple((i, i + 64) for i in range(0, 4096, 64))
    assert requests[65:] == tuple((i, i + 2) for i in range(0, 1918, 2))
    print("Empty, deep, linked, flat and nested document cases passed.")


if __name__ == "__main__":
    main()
