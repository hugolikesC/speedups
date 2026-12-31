"""Check generated inputs using only small synthetic Markdown files."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def inspect(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    rows, requests = result
    assert type(rows) is tuple and len(rows) == len(docs) < 65536
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    for values, size in ((rows, 2), (requests, 4)):
        for record in values:
            assert type(record) is tuple and len(record) == size
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in record)
    assert all(-1 <= key < 2**31 - 1 and weight >= 0 for key, weight in rows)
    assert len(requests) % 8 == 0 and len(set(requests)) == len(requests)
    for i in range(0, len(requests), 8):
        left, right = requests[i][:2]
        assert 0 <= left < right <= len(rows)
        boundary = -1
        for l, r, lo, hi in requests[i:i + 8]:
            assert (l, r) == (left, right) and boundary == lo < hi
            boundary = hi
        assert boundary == 2**31 - 1
    spans = tuple(request[:2] for request in requests[::8])
    assert spans[0] == (0, len(docs))
    return rows, spans


def main():
    assert inspect((("README.md", b"", ()),)) == (((-1, 0),), ((0, 1),))
    linked = (
        ("A folder/a.md", "\ufeff```py\r\n# fake\r\n```\r\n## Café C# ###\r\nDeux mots.".encode(), (2, 3)),
        ("A folder/sub/b.md", "~~~~\n# fake\n~~~\n# hidden\n~~~~\n# 東京 🌱\nélève déjà".encode(), (2,)),
        ("B/Guide α.md", "###  ###\n# Rerun\né un".encode(), (3,)),
        ("B/Page β.md", b"#hash only\n\nnotes_2\n", (2,)),
        ("readme.md", b"####### seven\n    # nope\n~~~\n# never\n", ()),
    )
    rows, spans = inspect(linked)
    assert rows == ((7, 4), (4, 3), (0, 3), (-1, 4), (-1, 2))
    assert spans == ((0, 5), (2, 4), (0, 2))

    docs = tuple(
        (f"topics/unit {i // 10:03d}/f{i:04d}.md", f"# Topic {i}\nBody".encode(), (4996,))
        for i in range(4997)
    )
    rows, spans = inspect(docs)
    assert rows[0] == (7, 3) and rows[-1] == (10, 3)
    assert len(spans) == 128 and spans[1] == (4950, 4997)
    assert spans[101] == (4990, 4997)
    print("All document input checks passed")


if __name__ == "__main__":
    main()
