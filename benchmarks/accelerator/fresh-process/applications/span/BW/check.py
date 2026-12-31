"""Check generated depths and cursor windows without evaluating queries."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    depths, requests = batch
    assert type(depths) is tuple and len(depths) == n
    assert type(requests) is tuple and len(requests) == q
    assert batch == generate(seed, n, q)
    assert all(type(v) is int and -(2**31) <= v < 2**31 for v in depths)
    assert all(260 <= v <= 4840 for v in depths)
    assert all(abs(a - b) <= 330 for a, b in zip(depths, depths[1:]))
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n and right - left <= 501
        if 0 < left < right < n:
            assert right - left in (5, 11, 21, 41, 51, 101, 201, 501)
    if n >= 127 and q >= 30:
        assert 3 <= len(set(requests)) <= 2 * q // 3
        assert any(a == c and a != b for a, b, c in
                   zip(requests, requests[1:], requests[2:]))
    return batch


def main():
    empty = clipped = False
    for seed in (1, 2, 17, 59):
        for n, q in ((1, 0), (1, 4), (2, 17), (7, 1), (127, 30), (3000, 700)):
            depths, windows = check(seed, n, q)
            empty |= any(a == b for a, b in windows)
            clipped |= any(a == 0 and b == n for a, b in windows)
            if n == 3000:
                assert generate(seed, n, 30) == (depths, windows[:30])
                assert len(set(depths)) > 1
    assert empty and clipped
    assert generate(1, 127, 30) != generate(2, 127, 30)


if __name__ == "__main__":
    main()
