"""Validate the two runs and independently check the prefix alternative."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    inputs = example(n)
    assert inputs == example(n)
    assert type(inputs) is tuple and len(inputs) == 2
    rows, requests = inputs
    assert type(rows) is tuple and 0 < len(rows) <= 32768
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
    for request in requests:
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int for x in request)
        l, r, lo, hi = request
        assert 0 <= l < r <= len(rows)
        assert -(2**31) <= lo < hi < 2**31
        assert (lo, hi) == (500, 700)

    width = requests[0][1]
    k = len(requests) // 2
    assert k > 0 and len(requests) == 2 * k
    assert requests[0][0] == 0 and requests[-1][1] == len(rows)
    assert requests[k - 1][1] < requests[k][0]
    scans = reads = 0
    for run in (requests[:k], requests[k:]):
        base, end = run[0][0], run[-1][1]
        counts, sums = [0], [0]
        for i in range(base, end):
            key, weight = rows[i]
            keep = 500 <= key < 700
            counts.append(counts[-1] + int(keep))
            sums.append(sums[-1] + (weight if keep else 0))
            reads += 1
        for j, (l, r, lo, hi) in enumerate(run):
            assert l == base + j and r - l == width
            selected = [w for key, w in rows[l:r] if lo <= key < hi]
            scans += r - l
            assert (len(selected), sum(selected)) == (
                counts[r - base] - counts[l - base],
                sums[r - base] - sums[l - base],
            )
    assert scans == 2 * width * k <= 12 * len(rows)
    assert reads == 2 * (width + k - 1)
    if n == 4096:
        assert width > 16 and scans == 12 * len(rows) == 393216
        assert reads == 1790 and len(requests) == 1024


if __name__ == "__main__":
    for size in (1, 4, 8, 9, 127, 191, 192, 193, 4096):
        check(size)
