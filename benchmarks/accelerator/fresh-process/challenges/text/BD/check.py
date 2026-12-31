"""Structural and counting checks for the binary word cases."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def plain(text, request):
    l, r, word = request
    m = len(word)
    return sum(1 for i in range(l, r - m + 1) if text[i:i + m] == word)


def check():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        name, text, requests = case
        assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", name)
        assert type(text) is bytes and len(text) <= 4096
        assert type(requests) is tuple and len(requests) <= 240
        for request in requests:
            assert type(request) is tuple and len(request) == 3
            l, r, word = request
            assert type(l) is int and type(r) is int and 0 <= l <= r <= len(text)
            assert type(word) is bytes and 1 <= len(word) <= 64

    by_name = {name: (text, requests) for name, text, requests in batch}
    assert len(by_name) == len(batch)
    for name, expected in (
        ("empty-text", (0, 0)),
        ("no-queries", ()),
        ("exact-fit", (1, 0, 1, 0, 1, 0, 1)),
    ):
        text, requests = by_name[name]
        assert tuple(plain(text, req) for req in requests) == expected

    for name in ("tiny-overlap", "dense-64"):
        text, requests = by_name[name]
        assert len({w for _, _, w in requests}) == 1
        for l, r, w in requests[:21] + requests[21::19]:
            assert plain(text, (l, r, w)) == max(0, r - l - len(w) + 1)
    dense, repeated = by_name["dense-64"]
    assert len(repeated) == 240 and plain(dense, repeated[0]) == 4033

    # Mirroring the interval and the word preserves every overlapping match.
    tail, a = by_name["near-tail"]
    head, b = by_name["near-head"]
    n = len(tail)
    assert head == tail[::-1]
    assert b == tuple((n - r, n - l, w[::-1]) for l, r, w in a)
    for req, rev in zip(a, b):
        l, r, _ = req
        expected = sum(1 for p in (0, 1024, 2048) if l <= p and p + 64 <= r)
        assert plain(tail, req) == plain(head, rev) == expected

    base, windows = by_name["words-63"]
    assert len(base) == 4096 and len(windows) == 193
    for size in (63, 64, 65):
        text, requests = by_name[f"words-{size}"]
        assert text == base and len({w for _, _, w in requests}) == size
        assert tuple(q[:2] for q in requests) == tuple(q[:2] for q in windows)
        for l, r, w in requests:
            start = 64 * (w[-1] - 1)
            expected = 1 if l <= start and start + 64 <= r else 0
            assert plain(text, (l, r, w)) == expected
    text, requests = by_name["words-65"]
    assert tuple(plain(text, requests[i]) for i in (0, 64, 65, -1)) == (0, 1, 1, 0)

    for name, size, period in (("periodic-128", 128, 2), ("byte-240", 240, 256)):
        text, requests = by_name[name]
        assert len({w for _, _, w in requests}) == size
        for l, r, w in requests[::7] + requests[-1:]:
            phase = w[0] if period == 256 else w[0] // 255
            first = l + (phase - l) % period
            assert plain(text, (l, r, w)) == len(range(first, r - len(w) + 1, period))


if __name__ == "__main__":
    check()
    print("All 12 cases passed")
