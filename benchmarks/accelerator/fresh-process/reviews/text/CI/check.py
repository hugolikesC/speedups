"""Check the duty logs and the fragment frequencies used in the review."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    result = example(n)
    assert type(result) is tuple and len(result) == 2 and result == example(n)
    data, requests = result
    assert type(data) is bytes and len(data) == 8 * n <= 32768
    assert type(requests) is tuple and len(requests) == 128 <= 1024
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        l, r, word = request
        assert type(l) is int and type(r) is int and (l, r) == (0, len(data))
        assert type(word) is bytes and len(word) == 7
    assert tuple(word for _, _, word in requests) == tuple(
        bytes(bits) for bits in product(b"01", repeat=7)
    )

    # Every fourth start repeats its pattern. The last two phases lose one start.
    expected = {
        b"0011001": 2 * n - 1, b"0110011": 2 * n - 1,
        b"1100110": 2 * n - 2, b"1001100": 2 * n - 2,
    }
    weeks = Counter(data[i:i + 7] for i in range(len(data) - 6))
    assert sum(weeks.values()) == len(data) - 6
    assert all(weeks[word] == expected.get(word, 0) for _, _, word in requests)

    pairs = Counter(data[i:i + 2] for i in range(len(data) - 1))
    assert set(pairs) == {b"00", b"01", b"10", b"11"}
    assert min(pairs.values()) == 2 * n - 1
    if n == 4096:
        assert len(data) - 6 >= 64
        assert sum(r - l + 1 - len(w) for l, r, w in requests) == 4193536
        assert 4193536 > 8 * (len(data) + 65536)
        assert 8 * min(pairs.values()) > len(data)
        assert len(data) * len(requests) == 4194304


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All four duty logs passed")
