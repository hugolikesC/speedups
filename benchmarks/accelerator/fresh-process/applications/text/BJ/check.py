"""Validate the spool layout and request mix on small deterministic examples."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    data, requests = result
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    assert data == generate(seed, n + 1, 0)[0][:n]

    initial = int.from_bytes(data[:2], "little")
    for offset in range(0, n, 64):
        label = data[offset:offset + 64]
        if len(label) >= 2:
            number = int.from_bytes(label[:2], "little")
            assert number == (initial + offset // 64) % 65536
        if len(label) == 64:
            assert label.endswith(b"\x00" * 6)
            asset, task, status, end = label[2:].rstrip(b"\x00").split(b"\r\n")
            assert asset.startswith(b"ASSET ") and task.startswith(b"TASK ")
            assert status.startswith(b"STATUS ") and end == b""

    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n
        assert type(word) is bytes and 1 <= len(word) <= 64

    for i in range(0, q - 5, 6):
        group = requests[i:i + 6]
        assert any(l == 0 and r == n for l, r, _ in group)
        assert any(r - l <= 32 for l, r, _ in group)
        assert any(w.startswith(b"CRANE-") and w not in data for _, _, w in group)
        assert any(w in data[l:r] for l, r, w in group)
        assert any(2 <= len(w) <= 5 and w == b"\0" * len(w) for _, _, w in group)

    if n >= 127 and q >= 30:
        assert len({len(w) for _, _, w in requests}) >= 4
        assert any(r - l >= n // 2 and w.startswith(b"CRANE-") for l, r, w in requests)
        assert any(0 < r - l <= 64 and len(w) >= 2 and w == b"\0" * len(w)
                   and w + b"\0" in data[l:r] for l, r, w in requests)


if __name__ == "__main__":
    for seed in (1, 2, 73, 1059):
        for size in ((1, 0), (1, 4), (1, 6), (2, 7), (63, 11), (64, 0), (64, 12),
                     (65, 13), (127, 30), (128, 31), (3000, 700)):
            check(seed, *size)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Archive and request checks passed")
