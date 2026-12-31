"""Check the separated ranges, overlapping answers and work calculation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    pair = example(n)
    assert type(pair) is tuple and len(pair) == 2 and pair == example(n)
    data, requests = pair
    size = 8 * n
    assert type(data) is bytes and len(data) == size <= 32768
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    pad = (size - 8) // 2
    width = min(pad, 64)
    assert data == bytes(pad) + b"OCCUPIED" + bytes(pad)
    assert len(requests) == 3 + 2 * max(0, width - 8)

    direct = 0
    for i, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= size
        assert type(word) is bytes and 1 <= len(word) <= 64
        starts = range(left, right - len(word) + 1)
        direct += len(starts)
        hits = sum(data.startswith(word, p) for p in starts)
        if i < 3:
            assert (left, right, len(word)) == (0, size, 8)
            assert hits == (1, 0, 0)[i]
        else:
            length = 9 + (i - 3) // 2
            assert word == bytes(length)
            assert (left, right) == ((0, width), (size - width, size))[(i - 3) % 2]
            assert hits == width - length + 1

    if width >= 9:
        assert direct > 2 * size
    # Every true occurrence in the envelope survives any fragment filter.
    envelope_hits = sum(2 * (pad - k + 1) for k in range(9, width + 1))
    if n == 4096:
        assert direct == 101475 and envelope_hits == 1830584


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All four examples passed")
