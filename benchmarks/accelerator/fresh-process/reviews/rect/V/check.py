"""Check the example and its analytical row-visit counts without timing."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def projection_counts(first, stop, cuts):
    # In the full-size case each second contains 32 rows, and every
    # positional interval stays full after any number of projections.
    size = 32 * (stop - first)
    if len(cuts) <= 4:
        assert stop - first == 2
        return 0, len(cuts) * size
    pivot = cuts[len(cuts) // 2]
    assert 2 * pivot == first + stop and cuts.count(pivot) == 2
    low = tuple(c for c in cuts if c < pivot)
    high = tuple(c for c in cuts if c > pivot)
    left, scans_l = projection_counts(first, pivot, low)
    right, scans_r = projection_counts(pivot, stop, high)
    return size + left + right, scans_l + scans_r


def check(n):
    pair = example(n)
    assert type(pair) is tuple and len(pair) == 2 and pair == example(n)
    rows, requests = pair
    assert type(rows) is tuple and len(rows) == 8 * n <= 32768
    assert type(requests) is tuple and len(requests) == (n + 3) // 4 <= 1024
    for records, width in ((rows, 2), (requests, 4)):
        for entry in records:
            assert type(entry) is tuple and len(entry) == width
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in entry)
    frequencies = Counter(key for key, _ in rows)
    assert set(frequencies) == set(range(len(requests)))
    for i, request in enumerate(requests):
        assert request == (0, len(rows), i, i + 1)
        assert frequencies[i] == 8 * min(4, n - 4 * i)
    if n == 4096:
        cuts = tuple(sorted(c for request in requests for c in request[2:]))
        assert projection_counts(0, len(requests), cuts) == (294912, 65664)


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All fixtures and analytical counts passed")
