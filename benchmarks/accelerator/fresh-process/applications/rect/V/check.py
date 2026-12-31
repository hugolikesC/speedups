"""Validate deterministic warehouse inputs without running a range solver."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def record(value, arity):
    assert type(value) is tuple and len(value) == arity
    assert all(type(x) is int and -(2**31) <= x < 2**31 for x in value)


def check(seed, n, q):
    data = generate(seed, n, q)
    assert data == generate(seed, n, q)
    assert type(data) is tuple and len(data) == 2
    rows, requests = data
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    for row in rows:
        record(row, 2)
        aisle, delta = row
        assert 1 <= aisle <= 8
        assert -6 <= delta <= -1 or delta in (6, 12, 24)

    windows = set()
    for request in requests:
        record(request, 4)
        l, r, lo, hi = request
        assert 0 <= l <= r <= n and r - l <= 24
        assert 1 <= lo <= 9 and 1 <= hi <= 9
        if l < r:
            assert r == n or r - l >= 8
            windows.add((l, r))
    pairs = sorted(windows)
    assert all(a[1] <= b[0] for a, b in zip(pairs, pairs[1:]))
    if q:
        l, r, lo, hi = requests[0]
        assert l < r and hi == lo + 1
        assert len(windows) <= (q + 2) // 3
    if n == 3000 and q == 700:
        assert len({a for a, _ in rows}) == 8
        assert any(d < 0 for _, d in rows) and any(d > 0 for _, d in rows)
        assert len(set(requests)) < q
        assert any(l == r for l, r, _, _ in requests)
        assert any(lo > hi for _, _, lo, hi in requests)
    return data


if __name__ == "__main__":
    for seed in (1, 2, 3, 47):
        for n, q in ((1, 0), (1, 4), (2, 1), (9, 19), (24, 0), (25, 2),
                     (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Warehouse generator checks passed")
