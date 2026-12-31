"""Check the archive data and the three trailing windows at each stop."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    heights, requests = batch
    assert type(heights) is tuple and len(heights) == n
    assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in heights)
    assert all(-3278 <= v <= 3278 for v in heights)
    assert type(requests) is tuple and len(requests) == q
    for i, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is type(right) is int
        assert 0 <= left < right <= n
        assert right == requests[i - i % 3][1]
        width = (6 * 4, 25 * 4, 14 * 24 * 4)[i % 3]
        assert right - left == min(right, width)
    if n == 1:
        assert requests == ((0, 1),) * q
    if n >= 127:
        assert min(heights) < 0 < max(heights)
    if n == 3000:
        assert len({r for _, r in requests}) > 1
        assert generate(seed, n, 0)[0] == heights
        assert generate(seed, n, 11)[1] == requests[:11]


if __name__ == '__main__':
    for seed in (1, 2, 17, 503):
        for n, q in ((1, 0), (1, 4), (23, 1), (24, 2), (100, 5), (127, 30), (3000, 700)):
            validate(seed, n, q)
    a, b = generate(1, 127, 30), generate(2, 127, 30)
    assert a[0] != b[0] and a[1] != b[1]
    print('Checks passed.')
