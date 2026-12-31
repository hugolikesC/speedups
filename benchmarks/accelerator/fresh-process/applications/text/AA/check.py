"""Validate data and request structure independently of a solver."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    data, requests = result
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    assert data == generate(seed, n, 0)[0]

    codes = (b"-", b"A4", b"PEN", b"PAD", b"INK", b"TAPE", b"CLIP", b"FOLDER")
    fields = data.split(b"|")
    assert fields[0] == b"" and data.startswith(b"|")
    assert all(code in codes for code in fields[1:-1])
    assert any(code.startswith(fields[-1]) for code in codes)
    if n >= 127:
        assert any(a == b for a, b in zip(fields[1:-1], fields[2:-1]))

    words = tuple(b"|" + code + b"|" for code in codes)
    widths = tuple(min(n, width) for width in (32, 48, 64, 96))
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is type(right) is int
        assert 0 <= left < right <= n and right - left in widths
        assert type(word) is bytes and 1 <= len(word) <= 64 and word in words

    same_window = sum(a[:2] == b[:2] for a, b in zip(requests, requests[1:]))
    assert same_window >= q // 2
    if q >= 30:
        assert len({len(word) for _, _, word in requests}) > 1
    if n >= 127 and q >= 30:
        assert len({left for left, _, _ in requests}) > 1
        assert any(word + word[1:] in data[l:r] for l, r, word in requests)


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n, q in ((1, 0), (1, 4), (2, 1), (12, 9), (31, 7), (32, 12),
                     (96, 0), (97, 17), (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
