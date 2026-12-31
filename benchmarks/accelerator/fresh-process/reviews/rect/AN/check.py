"""Check valid inputs, the scan counts and the sliding-window identity."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def contribution(row):
    temperature, watts = row
    return (1, watts) if -20 <= temperature < 20 else (0, 0)


def check_offsets():
    # Model the finite-width arithmetic independently of the Rust compiler.
    values = (-(1 << 31), -21, -20, -1, 0, 1, 19, 20, (1 << 31) - 1)
    for low in values:
        for high in values:
            width = (high - low) % (1 << 32)
            for key in values:
                hit = low < high and (key - low) % (1 << 32) < width
                assert hit == (low <= key < high)
                for weight in values:
                    assert (weight & -int(hit)) == (weight if hit else 0)


def check(n):
    case = example(n)
    assert type(case) is tuple and len(case) == 2 and case == example(n)
    rows, requests = case
    assert type(rows) is tuple and len(rows) == 8 * n <= 32768
    assert type(requests) is tuple and len(requests) == min(n + 1, 1024)
    assert len(set(requests)) == len(requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
    for request in requests:
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int for x in request)
        l, r, lo, hi = request
        assert 0 <= l <= r <= len(rows) and r - l == 7 * n
        assert (lo, hi) == (-20, 20)
    assert requests[0][0] == 0 and requests[-1][1] == len(rows)

    # Independent prefix totals use ordinary signed comparisons.
    counts = [0]
    sums = [0]
    for key, weight in rows:
        hit = -20 <= key < 20
        counts.append(counts[-1] + int(hit))
        sums.append(sums[-1] + (weight if hit else 0))

    count = total = visits = 0
    left = right = 0
    for l, r, _, _ in requests:
        if right:
            assert left < l < right < r
        while left < l:
            c, w = contribution(rows[left])
            count -= c
            total -= w
            left += 1
            visits += 1
        while right < r:
            c, w = contribution(rows[right])
            count += c
            total += w
            right += 1
            visits += 1
        assert (count, total) == (counts[r] - counts[l], sums[r] - sums[l])

    scans = sum(r - l for l, r, _, _ in requests)
    assert scans == 7 * n * len(requests) and visits == 9 * n
    if n == 4096:
        assert (scans, visits) == (29_360_128, 36_864)


if __name__ == "__main__":
    check_offsets()
    for size in (1, 4, 127, 4096):
        check(size)
    print("All four sizes passed")
