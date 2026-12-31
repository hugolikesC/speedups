"""Check the fixture and the work argument without running the Rust code."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    result = example(n)
    assert type(result) is tuple and len(result) == 2
    assert result == example(n)
    rows, requests = result
    assert type(rows) is tuple and len(rows) == 8 * n <= 32768
    assert type(requests) is tuple and len(requests) == min(n, 1024)
    assert len(set(requests)) == len(requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in row)
    for i, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 4
        assert all(type(v) is int for v in request)
        l, r, low, high = request
        assert 0 <= l < r <= len(rows) and (low, high) == (1600, 1700)
        if i:
            prev = requests[i - 1]
            assert (l, r) == (prev[0] + 1, prev[1] + 1)
    assert requests[-1][1] == len(rows)

    # Check a rolling update against independent window scans.
    count = total = visits = 0
    for i, (l, r, low, high) in enumerate(requests):
        if i:
            k, w = rows[l - 1]
            if low <= k < high:
                count -= 1
                total -= w
            visits += 1
        for j in range(r - 1 if i else l, r):
            k, w = rows[j]
            if low <= k < high:
                count += 1
                total += w
            visits += 1
        if i in (0, 1, len(requests) // 2, len(requests) - 1):
            weights = tuple(w for k, w in rows[l:r] if low <= k < high)
            assert (count, total) == (len(weights), sum(weights))

    if n == 4096:
        shift = max(6, (len(rows).bit_length() - 1) // 2 + 2)
        width = 1 << shift
        assert width == 512 and len(rows) % width == 0
        assert all(r - l == width for l, r, _, _ in requests)
        # With these widths a complete block requires exact alignment.
        aligned = tuple(l for l, _, _, _ in requests if l % width == 0)
        assert aligned == (31744, 32256) and 2 * shift == 18
        assert sum(r - l for l, r, _, _ in requests) == 524288
        assert visits == 2558
        assert {1600, 1700} <= {k for k, _ in rows[requests[0][0]:]}


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All four fixtures and the rolling work count passed")
