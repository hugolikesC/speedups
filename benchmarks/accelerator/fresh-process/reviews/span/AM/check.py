"""Check valid spans and compare incremental summaries with fresh slices."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    args = example(n)
    assert type(args) is tuple and len(args) == 2 and args == example(n)
    data, requests = args
    assert type(data) is tuple and len(data) == 8 * n <= 32768
    assert all(type(x) is int and -(2**31) <= x < 2**31 for x in data)
    assert min(data) < 0 < max(data)
    width = min(480, len(data))
    assert type(requests) is tuple and len(requests) == width + 1 <= 1024
    assert len(set(requests)) == len(requests)
    start = len(data) - width
    low = high = None
    total = visits = updates = 0
    for i, req in enumerate(requests):
        assert type(req) is tuple and len(req) == 2
        l, r = req
        assert type(l) is int and type(r) is int and 0 <= l <= r <= len(data)
        assert (l, r) == (start, start + i)
        if i:
            x = data[r - 1]
            low = x if low is None else min(low, x)
            high = x if high is None else max(high, x)
            total += x
            updates += 1
        window = data[l:r]
        visits += len(window)
        expected = min(window, default=None), max(window, default=None), sum(window)
        assert (low, high, total) == expected
    assert visits == width * (width + 1) // 2 and updates == width
    if n == 4096:
        assert (visits, updates) == (115_440, 480)
        assert 8 * sum(r - l >= 16 for l, r in requests) == 3720
        assert visits <= 4 * len(data) + 24 * len(requests) == 142_616


if __name__ == "__main__":
    for size in (1, 4, 59, 60, 61, 127, 4096):
        check(size)
    print("All range, count and incremental checks passed.")
