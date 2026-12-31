"""Check the calibration generator without running a query engine."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


MIN_INT, MAX_INT = -(1 << 31), (1 << 31) - 1
FULL_SCALE = 250 * (1 << 23)


def check(seed, n, q):
    data = generate(seed, n, q)
    assert type(data) is tuple and len(data) == 2
    rows, requests = data
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    assert data == generate(seed, n, q)
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and MIN_INT <= x <= MAX_INT for x in row)
        key, weight = row
        assert -FULL_SCALE <= key < FULL_SCALE and key % 250 == 0
        assert abs(weight) < 800_000

    for request in requests:
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int for x in request)
        left, right, lo, hi = request
        assert 0 <= left <= right <= n
        assert left == right or 2 * (right - left) >= n
        assert MIN_INT <= lo <= MAX_INT and MIN_INT <= hi <= MAX_INT
        if (lo, hi) != (MIN_INT, MAX_INT):
            assert all(-FULL_SCALE <= x <= FULL_SCALE and x % 250 == 0
                       for x in (lo, hi))

    if n >= 127:
        keys, weights = zip(*rows)
        assert min(keys) < -1_500_000_000 and max(keys) > 1_500_000_000
        assert min(weights) < 0 < max(weights)
        assert len(set(keys)) > n // 2
        # Beyond 1.5 V, even the smallest gain term dominates offset and noise.
        signs = {key * error > 0 for key, error in rows if abs(key) > 1_500_000_000}
        assert len(signs) == 1
    if n >= 127 and q >= 700:
        assert any(l == r for l, r, _, _ in requests)
        assert any(lo > hi for _, _, lo, hi in requests)
        assert any(lo == hi for _, _, lo, hi in requests)
        assert any((lo, hi) == (MIN_INT, MAX_INT) for _, _, lo, hi in requests)
        assert any(l < r and lo < hi
                   and (lo, hi) == tuple(sorted((rows[l][0], rows[r - 1][0])))
                   for l, r, lo, hi in requests)
        assert sum(hi - lo >= FULL_SCALE // 2 for _, _, lo, hi in requests) > q // 2


if __name__ == '__main__':
    for seed in (1, 2, 109, 7817):
        for n, q in ((1, 0), (1, 4), (2, 31), (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    assert generate(1, 127, 0)[0] == generate(1, 127, 30)[0]
    print('Calibration generator checks passed.')
