"""Check validity, nesting and the source-level work counts."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    result = example(n)
    assert type(result) is tuple and len(result) == 2
    assert result == example(n)
    values, requests = result
    size = len(values)
    assert type(values) is tuple and size == 8 * n <= 32_768
    assert all(type(v) is int and -(2**31) <= v < 2**31 for v in values)
    assert values[0] != values[-1]
    assert type(requests) is tuple and len(requests) == 2 * min(n, 512) <= 1024
    assert len(set(requests)) == len(requests)

    left_end, right_start = 0, size
    interior = edge_reads = 0
    for i, span in enumerate(requests):
        assert type(span) is tuple and len(span) == 2
        l, r = span
        assert type(l) is type(r) is int and 0 <= l < r <= size
        if i % 2 == 0:
            assert l == 0 and r == left_end + 1
            left_end = r
        else:
            assert r == size and l == right_start - 1
            right_start = l
        assert left_end <= right_start
        edge_reads += min(32, r - l)
        if r - l > 32:
            interior += r - l - 32
            first, stop = (l + 15) // 16, r // 16
            assert first < stop
            width = 1 << ((stop - first).bit_length() - 1)
            assert first <= stop - width <= first + width <= stop
            assert l <= 16 * first <= l + 16
            assert r - 16 <= 16 * stop <= r

    assert left_end + size - right_start == len(requests)
    if n == 4096:
        assert interior == 230_880 > 2 * size
        assert 2 * size + edge_reads == 97_312
        assert len(requests) == 1024
        assert sum(r - l for l, r in requests) > 4 * size + 24 * len(requests)


if __name__ == "__main__":
    for n in (1, 4, 127, 4096):
        check(n)
    print("Checks passed")
