"""Local checks with synthetic Markdown only."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    rows, requests = result
    assert type(rows) is tuple and len(rows) <= 64_000
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    assert len(requests) % 8 == 0
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= row[1] < 1 << 31 and row[1] > 0
    cuts = (0, 1, 41, 81, 101, 121, 161, 241, (1 << 31) - 1)
    left = 0
    for offset in range(0, len(requests), 8):
        right = requests[offset][1]
        assert left <= right <= len(rows)
        for i, query in enumerate(requests[offset:offset + 8]):
            assert type(query) is tuple and all(type(x) is int for x in query)
            assert query == (left, right, cuts[i], cuts[i + 1])
        left = right
    assert left == len(rows)
    return result


def check():
    rows, requests = checked((("blank.md", b"", ()),))
    assert not rows and len(requests) == 8

    docs = (
        ("Intro.md", "é\r\n\n".encode(), (1, 3, 1, 2)),
        ("api guide/B.md", ("猫" * 40 + "\r\n" + "a" * 41 + "\n").encode(), (0, 3)),
        ("api guide/nested/N.md", "☃".encode(), (1,)),
        ("api guide/x.md", ("a" * 80 + "\r" + "𝄞" * 81).encode(), (1, 1)),
        ("empty.md", b"", ()),
    )
    rows, requests = checked(docs)
    assert rows == ((40, 122), (41, 42), (80, 81), (81, 324), (1, 4), (0, 1), (1, 3))
    assert tuple(q[:2] for q in requests[::8]) == ((0, 4), (4, 6), (6, 7))
    assert sum(size for _, size in rows) == sum(len(blob) for _, blob, _ in docs)
    answers = []
    for left, right, low, high in requests[:8]:
        sizes = [w for k, w in rows[left:right] if low <= k < high]
        answers.append((len(sizes), sum(sizes)))
    assert answers == [(0, 0), (1, 122), (2, 123), (1, 324)] + [(0, 0)] * 4

    # Many links to one destination directory from a single file count once.
    votes = (
        ("a/a.md", b"a", (2, 3, 4, 2)),
        ("b/b.md", b"bb", (0,)),
        ("z/1.md", b"zzz", (0,)),
        ("z/2.md", b"zzzz", ()),
        ("z/3.md", b"zzzzz", ()),
    )
    assert checked(votes)[0] == ((1, 1), (3, 3), (4, 4), (5, 5), (2, 2))

    # 192 directories, sixteen files each. The last has all the incoming
    # links. The first has only sixteen lines and returns its unused share.
    many = tuple(
        (f"set {d:03}/note {i:02}.md",
         b"\n" if d == 0 else (b"xy\n" if d == 191 else b"x\n") * 33,
         (3071,))
        for d in range(192) for i in range(16)
    )
    rows, requests = checked(many)
    assert len(rows) == 64_000 and len(requests) == 1024
    sizes = [r - l for l, r, _, _ in requests[::8]]
    assert sizes == [504, 16] + [504] * 102 + [503] * 24
    assert rows[:504] == ((2, 3),) * 504 and rows[504:520] == ((0, 1),) * 16


if __name__ == "__main__":
    check()
