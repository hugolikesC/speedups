"""Check the synthetic gauge records and filters without answering queries."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    rows, requests = result
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    assert rows == generate(seed, n, 0)[0]
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and -(1 << 31) <= x < 1 << 31 for x in row)
        tips, difference = row
        assert 0 <= tips <= 30 and 0 <= tips + difference <= 32
    for query in requests:
        assert type(query) is tuple and len(query) == 4
        assert all(type(x) is int for x in query)
        left, right, lo, hi = query
        assert 0 <= left <= right <= n
        assert all(-(1 << 31) <= x < 1 << 31 for x in (lo, hi))
    return result


def main():
    archives = []
    for seed in (1, 2, 3):
        for n, q in ((1, 0), (1, 4), (127, 30), (3000, 700)):
            rows, queries = check(seed, n, q)
            if n == 3000:
                archives.append(rows)
                assert (0, 0) in rows and any(tips > 1 for tips, _ in rows)
                assert any(d < 0 for _, d in rows) and any(d > 0 for _, d in rows)
                lengths = {r - l for l, r, _, _ in queries}
                assert 0 in lengths and max(lengths) > 672
                assert any(lo > hi for _, _, lo, hi in queries)
                assert any(lo == hi for _, _, lo, hi in queries)
                assert any(lo < 0 for _, _, lo, _ in queries)
    assert archives[0] != archives[1] != archives[2]
    print("Gauge generation checks passed.")


if __name__ == "__main__":
    main()
