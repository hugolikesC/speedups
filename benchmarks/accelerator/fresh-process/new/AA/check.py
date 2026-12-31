"""Validate generated route records and ordered chart requests."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def record(item, width):
    assert type(item) is tuple and len(item) == width
    assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in item)


def validate(job, n, q):
    assert type(job) is tuple and len(job) == 2
    rows, requests = job
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    for i, row in enumerate(rows):
        record(row, 2)
        height, elapsed = row
        assert -40 <= height <= 3000
        assert 1371 <= elapsed <= 13091
        if i:
            assert abs(height - rows[i - 1][0]) <= 2

    for i, request in enumerate(requests):
        record(request, 4)
        l, r, lo, hi = request
        assert 0 <= l < r <= n and lo < hi
        if i % 5 == 0:
            start, end, bottom = l, r, lo
            step = hi - lo
            assert step in (10, 25, 50, 100) and bottom % step == 0
            shortest, longest = {
                10: (25, 200), 25: (201, 1000), 50: (1001, 6000), 100: (n, n)
            }[step]
            assert min(n, shortest) <= r - l <= min(n, longest)
            # Even a truncated chart is centered on an existing route sample.
            mid = bottom + 2 * step
            assert any(mid <= rows[j][0] < mid + step for j in range(l, r))
        assert (l, r) == (start, end)
        assert lo == bottom + (i % 5) * step and hi == lo + step


def main():
    sizes = ((1, 0), (1, 4), (73, 7), (127, 30), (3000, 700))
    seeds = (2, 19, 101)
    for n, q in sizes:
        jobs = tuple(generate(seed, n, q) for seed in seeds)
        for seed, job in zip(seeds, jobs):
            validate(job, n, q)
            assert job == generate(seed, n, q)
        if n == 3000:
            assert jobs[0][0] != jobs[1][0] and jobs[0][1] != jobs[1][1]
    for n, q in ((0, 0), (1, -1)):
        try:
            generate(0, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid dimensions accepted")
    print("All generator checks passed.")


if __name__ == "__main__":
    main()
