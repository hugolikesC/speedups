"""Validate the generated readings and request boundaries."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def record(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    rows, requests = result
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    assert generate(seed, n, q) == result
    extra_rows, extra_requests = generate(seed, n, q + 1)
    assert extra_rows == rows and extra_requests[:-1] == requests

    for i, row in enumerate(rows):
        record(row, 2)
        outside, net = row
        assert -500 <= outside < 600
        if not 24 < i % 96 < 72:
            assert net >= 90

    for i, request in enumerate(requests):
        record(request, 4)
        l, r, lo, hi = request
        assert 0 <= l < r <= n and -500 <= lo < hi <= 600
        spot = any(l == max(0, r - k) for k in (8, 24, 48, 96))
        block = any(l % k == 0 and r == min(n, l + k) for k in (96, 672, 2880))
        assert spot or block
        # Only the second band of a block report begins at freezing.
        if lo == 0:
            assert block and i > 0 and requests[i - 1] == (l, r, -500, 0)
            assert hi in range(160, 201, 10)
            if i + 1 < q:
                vent = requests[i + 1][3]
                assert vent in range(240, 291, 10)
                assert requests[i + 1] == (l, r, hi, vent)
                if i + 2 < q:
                    assert requests[i + 2] == (l, r, vent, 600)
    return result


def main():
    for n, q in ((1, 0), (1, 4), (96, 7), (127, 30), (3000, 700)):
        results = tuple(check(seed, n, q) for seed in (7, 43, 216))
        if n == 3000:
            assert len({rows for rows, _ in results}) == len(results)
            assert len({requests for _, requests in results}) == len(results)
    print("OK")


if __name__ == "__main__":
    main()
