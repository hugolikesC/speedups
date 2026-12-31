"""Determinism, representation and physical bounds of the inspection model."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def verify(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    values, requests = result
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    assert result == generate(seed, n, q)
    assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in values)
    assert all(-25 <= x <= 45 for x in values)

    # Every mould has an even cavity count, so these pairs share a shot.
    for a, b in zip(values[::2], values[1::2]):
        assert abs(a - b) <= 20

    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n
        assert right - left <= 12 * 12 * 10
    if n == 1:
        assert all(window in ((0, 0), (0, 1), (1, 1)) for window in requests)
    if n > 12 * 12 * 10 and q >= 100:
        lengths = {right - left for left, right in requests}
        assert 1 in lengths and max(lengths) > 144
        assert len(set(values)) < n
        assert min(values) < 0 < max(values)
        assert generate(seed, n, 0)[0] == values
        assert generate(seed, 127, 0)[0] == values[:127]


if __name__ == '__main__':
    for seed in (1, 2, 13, 38):
        for n, q in ((1, 0), (1, 4), (3, 27), (127, 30), (3000, 700)):
            verify(seed, n, q)
    assert generate(1, 127, 30)[0] != generate(2, 127, 30)[0]
    print('Generator checks passed.')
