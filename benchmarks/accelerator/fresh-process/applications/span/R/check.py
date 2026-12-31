"""Check the generated inputs without invoking a range solver."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    values, requests = batch
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in values)
    assert len(set(values)) <= 6
    if n >= 127:
        assert len(set(values)) >= 2
        assert any(a == b for a, b in zip(values, values[1:]))
    if n >= 3000:
        standby = min(values)
        assert standby in range(180, 281, 20)
        assert {v - standby for v in values} <= {0, 300, 1200, 1500, 1800, 2700}

    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        left, right = pair
        assert type(left) is type(right) is int
        assert 0 <= left <= right <= n
        assert any(left == max(0, right - span) for span in (1, 5, 15))
    if n >= 3000 and q >= 700:
        assert {1, 5, 15} <= {right - left for left, right in requests}


if __name__ == "__main__":
    for seed in (1, 2, 41, 97):
        for n, q in ((1, 0), (1, 4), (4, 32), (127, 30), (3000, 700)):
            check(seed, n, q)
    print("Demand readings and window checks passed.")
