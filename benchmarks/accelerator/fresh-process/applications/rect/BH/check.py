"""Small deterministic checks of the factory inspection workload."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def records(items, size, fields):
    assert type(items) is tuple and len(items) == size
    for entry in items:
        assert type(entry) is tuple and len(entry) == fields
        assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in entry)


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    rows, requests = batch
    records(rows, n, 2)
    records(requests, q, 4)
    for error, weight in rows:
        assert -52 <= error <= 52
        excess = abs(error) - 8
        if excess <= 0:
            assert weight == -6
        else:
            assert 5 <= weight + 6 - 2 * excess <= 10

    for number, (left, right, low, high) in enumerate(requests, 1):
        assert 0 <= left <= right <= n
        if number % 25 == 0:
            assert 2 * (right - left) >= n
            assert (low, high) in ((-64, -8), (9, 65))
        else:
            assert right - left <= min(24, n)
            assert -20 <= low <= 20 and -20 <= high <= 20
    if n > 48:
        assert sum(r - l > 24 for l, r, _, _ in requests) == q // 25
    return batch


if __name__ == "__main__":
    samples = []
    for seed in (1, 29, 173):
        for size in ((1, 0), (1, 4), (1, 25), (24, 24), (49, 25), (127, 30)):
            check(seed, *size)
        rows, requests = check(seed, 3000, 700)
        assert generate(seed, 3000, 0) == (rows, ())
        assert generate(seed, 3000, 30) == (rows, requests[:30])
        assert any(weight < 0 for _, weight in rows)
        assert any(weight > 0 for _, weight in rows)
        assert any(left == right for left, right, _, _ in requests)
        assert any(left < right and low > high for left, right, low, high in requests)
        samples.append(rows)
    assert samples[0] != samples[1] != samples[2] != samples[0]
    print("Factory workload checks passed.")
