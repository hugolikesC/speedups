"""Check the generator contract and gallery-specific search shapes."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    data, requests = batch
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    assert data.startswith(b'<article data-gallery-kind="'[:n])
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n
        assert left <= n // 4 and n - right <= n // 4
        assert type(word) is bytes and 1 <= len(word) <= 64

    words = [word for _, _, word in requests]
    common = [word for word in words if word.startswith(b"data-gallery-")]
    if q >= 30:
        assert len(set(common)) > 1
        assert len({len(word) for word in words}) > 1
    if (n, q) == (3000, 700):
        assert b'</article>\n<article ' in data
        assert b'\n    <span data-gallery-slot="title">' in data
        assert b'data-gallery-slot="edition"' in data
        assert len(common) > q // 2
        assert any(left == 0 and right == n for left, right, _ in requests)
        assert any(0 < left < right < n for left, right, _ in requests)
        assert any(b'" data-gallery-layout="' in word for word in words)
        assert any(word.startswith(b'data-gallery-work="W') for word in words)
        retired = b'data-gallery-layout="carousel"'
        assert retired in words and retired not in data
        assert b"  " in words and b"   " in words
        assert min(map(len, words)) == 1 and max(map(len, words)) == 64
    return data


def main():
    exports = []
    for seed in (1, 2, 71):
        assert check(seed, 1, 0) == check(seed, 1, 4) == b"<"
        short = check(seed, 127, 30)
        full = check(seed, 3000, 700)
        assert full.startswith(short)
        assert check(seed, 3000, 0) == full
        exports.append(full)
    assert len(set(exports)) == len(exports)
    print("Gallery workload checks passed")


if __name__ == "__main__":
    main()
