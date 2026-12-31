"""Deterministic structural checks for the bus interchange data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(seed, n, q):
    data = generate(seed, n, q)
    assert type(data) is tuple and len(data) == 2
    assert data == generate(seed, n, q)
    rows, requests = data
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
        delay, places = row
        assert -320 <= delay <= 2200 and places in (40, 65, 85, 110)

    assert len(set(requests)) == q
    prev_left = prev_right = 0
    for j, request in enumerate(requests, 1):
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in request)
        left, right, lo, hi = request
        assert 0 <= left < right <= n
        assert -180 <= lo <= 180 and 60 <= hi <= 900
        assert prev_left <= left and prev_right <= right
        assert right == (j * n + q - 1) // q
        if right == prev_right:
            assert left == prev_left
        # Departures are one to twenty minutes apart over four hours.
        assert min(12, right) <= right - left <= min(240, right)
        prev_left, prev_right = left, right
    if q:
        assert prev_right == n
    return rows, requests


if __name__ == "__main__":
    for seed in (7, 31, 97):
        for n, q in ((1, 0), (1, 4), (13, 61), (32, 32), (127, 30), (241, 1)):
            validate(seed, n, q)
        assert generate(seed, 127, 0)[0] == generate(seed, 127, 30)[0]
        rows, requests = validate(seed, 3000, 700)
        assert min(d for d, _ in rows) < 0 < max(d for d, _ in rows)
        assert any(lo > hi for _, _, lo, hi in requests)
        assert any(lo < hi for _, _, lo, hi in requests)
        assert len({r - l for l, r, _, _ in requests}) > 1
    assert generate(7, 127, 30) != generate(31, 127, 30)
    print("Transit workload checks passed.")
