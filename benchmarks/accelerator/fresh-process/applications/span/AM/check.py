"""Check the immutable package stream and the ordering of its poll windows."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    values, requests = result
    assert type(values) is tuple and len(values) == n
    assert all(type(x) is int and 0 < x < 2**31 for x in values)
    assert all(171 <= x <= 12600 for x in values)
    assert type(requests) is tuple and len(requests) == q
    for interval in requests:
        assert type(interval) is tuple and len(interval) == 2
        left, right = interval
        assert type(left) is type(right) is int
        assert 0 <= left <= right <= n and right - left <= 600

    # The time-ordered path advances both endpoints. Each delivery moves
    # by at most one slot, including when a poll repeats an earlier window.
    chronological = sorted(requests)
    assert all(a[1] <= b[1] for a, b in zip(chronological, chronological[1:]))
    for i, interval in enumerate(requests):
        assert interval in chronological[max(0, i - 1):i + 2]
    if q:
        assert chronological[-1][1] == n
    if (n, q) == (1, 4):
        assert requests == ((0, 0), (0, 0), (0, 0), (0, 1))
    if (n, q) == (3000, 700):
        for side in (0, 1):
            reversals = sum(a[side] > b[side] for a, b in zip(requests, requests[1:]))
            assert 0 < reversals <= 1 + q // 20
        assert any(a < c < b < d for (a, b), (c, d) in zip(requests, requests[1:]))


if __name__ == "__main__":
    for seed in (1, 2, 17, 101):
        for n, q in ((1, 0), (1, 4), (7, 60), (127, 30), (700, 1), (3000, 700)):
            check(seed, n, q)
        assert generate(seed, 127, 0)[0] == generate(seed, 127, 30)[0]
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Passed shape, bounds, repeatability and sliding window checks.")
