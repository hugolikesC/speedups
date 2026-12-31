"""Check the example, its scan decision and a prefix per covered region."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    inputs = example(n)
    assert type(inputs) is tuple and len(inputs) == 2
    assert inputs == example(n)
    rows, requests = inputs
    assert type(rows) is tuple and 1 <= len(rows) <= 32768
    assert type(requests) is tuple and 1 <= len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)

    previous = end = -1
    visits = covered = regions = 0
    for request in requests:
        assert type(request) is tuple and len(request) == 4
        assert all(type(v) is int for v in request)
        left, right, low, high = request
        assert 0 <= left < right <= len(rows) and previous < left
        assert (low, high) == (80, 120)
        visits += right - left
        previous = left

        # A gap ends a region because every later start is at least left.
        if left > end:
            regions += 1
            origin = end = left
            count = total = 0
            prefix = [(0, 0)]
        while end < right:
            key, weight = rows[end]
            if low <= key < high:
                count += 1
                total += weight
            prefix.append((count, total))
            end += 1
            covered += 1
        a, b = prefix[left - origin], prefix[right - origin]
        selected = tuple(w for k, w in rows[left:right] if low <= k < high)
        assert (b[0] - a[0], b[1] - a[1]) == (len(selected), sum(selected))

    span = requests[-1][1] - requests[0][0]
    assert regions == 2 and span == len(rows)
    assert visits <= 8 * span
    if n >= 127:
        assert all(r - l > 32 for l, r, _, _ in requests)
        assert visits > 8 * covered
    if n == 4096:
        assert (len(requests), span, visits, covered) == (1024, 32768, 245760, 1502)
        assert all(r - l == 240 for l, r, _, _ in requests)
        assert {80, 120} <= {k for k, _ in rows}


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("Shape, scan counts and all prefix answers verified.")
