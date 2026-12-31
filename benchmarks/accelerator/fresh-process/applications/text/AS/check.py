"""Small deterministic checks for the synthetic status stream."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def _overlap_run(data, request):
    left, right, word = request
    for period in (1, 2, 4):
        if len(word) > period and word[period:] == word[:-period]:
            # Four successive starts, each closer than the word length.
            if word + word[-period:] * 3 in data[left:right]:
                return True
    return False


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    data, requests = result
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is type(right) is int and 0 <= left <= right <= n
        assert type(word) is bytes and 1 <= len(word) <= 64

    if q >= 30:
        assert len({len(w) for _, _, w in requests}) >= 4
    if n == 3000:
        assert b"\x00" * 32 in data and b"\x81\x82" * 16 in data
        assert any(0x40 <= byte < 0x80 for byte in data)
        assert any(l == 0 and r == n for l, r, _ in requests)
        assert any(l > 0 and r < n for l, r, _ in requests)
        assert {1, 64} <= {len(w) for _, _, w in requests}
        assert any(len(w) > r - l for l, r, w in requests)
        assert sum(_overlap_run(data, req) for req in requests) >= q // 5


if __name__ == "__main__":
    for seed in (1, 2, 3, 19):
        for n, q in ((1, 0), (1, 4), (2, 7), (64, 9), (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Status stream checks passed.")
