"""Check the workload using synthetic documents only."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def verify(docs):
    args = build(docs)
    assert args == build(docs)
    assert type(args) is tuple and len(args) == 2
    values, requests = args
    assert type(values) is tuple and len(values) == len(docs) <= 5000
    assert all(type(v) is int and 0 <= v < 2**31 for v in values)
    assert values == tuple(len(body) for _, body, _ in docs)
    assert type(requests) is tuple and 1 <= len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for window in requests:
        assert type(window) is tuple and len(window) == 2
        l, r = window
        assert type(l) is int and type(r) is int
        assert 0 <= l < r <= len(docs) and r - l <= 65
    return args


def check():
    assert verify((("README.md", b"", ()),)) == ((0,), ((0, 1),))
    small = (
        ("First page.md", "π".encode(), (1, 2)),
        ("Guides/Local map.md", "café".encode(), (0,)),
        ("Guides/海.md", "海".encode(), (2, 1)),
        ("Notes.md", b"", ()),
    )
    assert verify(small) == ((2, 5, 3, 0), ((0, 4),))

    # Two nonadjacent pages expand to the same window. Keep the first visit.
    repeated = {10: (20,), 12: (2,)}
    nested = tuple(
        (f"Manual/Part two/{i:02}.md", b"x", repeated.get(i, ()))
        for i in range(24)
    )
    _, windows = verify(nested)
    assert len(windows) == 23
    assert windows[10:13] == ((2, 21), (3, 20), (5, 22))

    # Exact distance 32 on both sides, an out-of-range link at 33, and
    # a nearby target across a folder boundary outside the base window.
    links = {32: (65, 64, 0, 0, 32), 62: (72,)}
    medium = tuple(
        (f"{i:03}.md" if i < 70 else f"Other/{i:03}.md", b"x", links.get(i, ()))
        for i in range(80)
    )
    _, windows = verify(medium)
    assert windows[32] == (0, 65)
    assert windows[62] == (54, 71)
    assert windows[0] == (0, 9) and windows[-1] == (71, 80)

    large = tuple(
        (f"Help/Shelf {i // 100:02}/{i:04}.md", b"a" * (i % 23), (i - 1,) if i else ())
        for i in range(5000)
    )
    _, windows = verify(large)
    assert len(windows) == 1024
    assert windows[0] == (0, 9) and windows[-1] == (4991, 5000)
    assert all(a < b for a, b in zip(windows, windows[1:]))
    # The 4,999 index steps spread over 1,023 gaps give strides of 4 or 5.
    centers = tuple(l + 8 for l, r in windows if r - l == 17)
    assert centers[0] == 9 and centers[-1] == 4989
    assert all(b - a in (4, 5) for a, b in zip(centers, centers[1:]))
    print("Toy corpus checks passed.")


if __name__ == "__main__":
    check()
