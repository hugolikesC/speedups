"""Validate the input family and the reverse scan proposed in the review."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worst import example


def aligned_cover(leaves, width):
    """Count maximal aligned blocks in a suffix of a perfect binary tree."""
    start = leaves - width
    nodes = 0
    while start < leaves:
        # The lowest set bit gives the largest block aligned at this start.
        start += (start & -start) if start else leaves
        nodes += 1
    return nodes


def check(n):
    pair = example(n)
    assert type(pair) is tuple and len(pair) == 2 and pair == example(n)
    values, requests = pair
    assert type(values) is tuple and len(values) == 8 * n <= 32_768
    assert all(type(x) is int and -(2**31) <= x < 2**31 for x in values)
    assert values[0] != values[-1]
    assert type(requests) is tuple and len(requests) == min(n, 1024)
    assert len(set(requests)) == len(requests)

    for width, request in enumerate(requests, 1):
        assert type(request) is tuple and len(request) == 2
        l, r = request
        assert type(l) is int and type(r) is int
        assert 0 <= l < r == len(values) and r - l == width
        x = values[l]
        if width == 1:
            low = high = total = x
        else:
            low, high, total = min(low, x), max(high, x), total + x
        window = values[l:r]
        assert (low, high, total) == (min(window), max(window), sum(window))

    if n == 4096:
        visits = sum(r - l for l, r in requests)
        threshold = 4 * len(values) + 24 * len(requests)
        assert visits == 524_800 and threshold == 155_648
        leaves = len(values) // 2
        assert leaves.bit_count() == 1 and 2 * leaves - 1 == 32_767
        assert sum(l % 2 for l, _ in requests) == 512
        pairs = tuple((r - l) // 2 for l, r in requests)
        assert all(aligned_cover(leaves, p) == p.bit_count() for p in pairs)
        assert sum(p.bit_count() for p in pairs) == 4_609


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All four input and reverse-scan checks passed")
