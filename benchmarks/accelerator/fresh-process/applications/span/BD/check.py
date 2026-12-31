"""Check recording and selection invariants without running a solver."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check(seed, n, q):
    result = workload.generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == workload.generate(seed, n, q)
    samples, requests = result
    assert type(samples) is tuple and len(samples) == n
    assert type(requests) is tuple and len(requests) == q
    assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in samples)
    if q > 13:
        assert workload.generate(seed, n, 13) == (samples, requests[:13])
    previous = None
    local = overviews = 0
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        left, right = pair
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n
        if n == 1:
            assert left == 0
            continue
        if pair == (0, n):
            assert 12 <= local <= 28
            overviews += 1
            local = 0
            previous = None
            continue
        local += 1
        width = right - left
        assert width <= min(2048, max(1, n // 4))
        if previous is not None and width > 1 and previous[1] > 1:
            assert width == previous[1]
            assert abs(left - previous[0]) <= max(1, width // 8)
        previous = left, width
    assert local <= 28
    if n > 1 and q >= 29:
        assert overviews
    if n == 3000 and q == 700:
        assert min(samples) < 0 < max(samples)
        assert any(a == b for a, b in requests)
        assert any(b == a + 1 for a, b in requests)
        assert any(1 < b - a < n for a, b in requests)


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n, q in ((1, 0), (1, 4), (2, 29), (31, 0), (48, 28),
                     (49, 29), (127, 30), (385, 53), (3000, 700)):
            check(seed, n, q)
    assert workload.generate(1, 127, 30) != workload.generate(2, 127, 30)
    print("Waveform workload checks passed")
