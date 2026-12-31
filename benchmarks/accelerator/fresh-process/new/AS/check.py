"""Validate the public inputs and the physical bounds of the preview model."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def validate(result, n, q):
    assert type(result) is tuple and len(result) == 2
    rows, requests = result
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q

    for row in rows:
        assert type(row) is tuple and len(row) == 2
        level, clipped = row
        assert type(level) is int and 0 <= level <= 1023
        assert type(clipped) is int and 0 <= clipped <= 14400
        assert (level == 1023) == (clipped >= 7200)
        assert level > 512 or clipped == 0

    # No shot ends inside the first second. Drift and wobble are bounded.
    for a, b in zip(rows[:23], rows[1:24]):
        assert abs(a[0] - b[0]) <= 11

    for query in requests:
        assert type(query) is tuple and len(query) == 4
        assert all(type(x) is int for x in query)
        first, end, lo, hi = query
        assert 0 <= first < end <= n
        assert 0 <= lo <= 1024 and 0 <= hi <= 1024


def check():
    seeds = (0, 1, 2, 37)
    sizes = ((1, 0), (1, 4), (24, 7), (127, 30), (3000, 700))
    crossed = False
    for n, q in sizes:
        examples = tuple(generate(seed, n, q) for seed in seeds)
        for seed, result in zip(seeds, examples):
            validate(result, n, q)
            assert result == generate(seed, n, q)
            rows, requests = result
            assert generate(seed, n, q // 2) == (rows, requests[:q // 2])
            if any(lo > hi for _, _, lo, hi in requests):
                crossed = True
        if n > 24:
            assert len({rows for rows, _ in examples}) == len(seeds)
            assert len({queries for _, queries in examples}) == len(seeds)
            assert any(w > 0 for rows, _ in examples for _, w in rows)
            assert any(w == 0 for rows, _ in examples for _, w in rows)
            assert any(r - l <= 49 for _, qs in examples for l, r, _, _ in qs)
            assert any((l, r) == (0, n) for _, qs in examples for l, r, _, _ in qs)
            assert any(
                a[:2] == b[:2] and ((a[2] != b[2]) != (a[3] != b[3]))
                for _, qs in examples for a, b in zip(qs, qs[1:])
            )
    assert crossed

    for n, q in ((0, 1), (1, -1)):
        try:
            generate(0, n, q)
        except ValueError:
            continue
        raise AssertionError((n, q))


if __name__ == "__main__":
    check()
    print("Passed all film input checks")
