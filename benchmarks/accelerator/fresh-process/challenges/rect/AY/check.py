"""Validate the cases and independently check selected rectangle answers."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reference(rows, request):
    l, r, lo, hi = request
    count = total = 0
    for i in range(l, r):
        key, weight = rows[i]
        if lo <= key < hi:
            count += 1
            total += weight
    return count, total


def is_i32(x):
    return type(x) is int and -(1 << 31) <= x < (1 << 31)


def verify_group(rows, group, use_reference):
    full, trimmed, both, skip, narrowed, repeat = group
    l, r, lo, hi = full
    assert l < r and lo < hi and full == repeat
    assert trimmed[2:] == full[2:] and narrowed[:2] == full[:2]
    assert both == trimmed[:2] + narrowed[2:]
    assert skip[0] == skip[1] or skip[2] >= skip[3]

    assert trimmed[:2] in ((l + 1, r), (l, r - 1))
    assert narrowed[2:] in ((lo + 1, hi), (lo, hi - 1))
    pivot = l if trimmed[0] != l else r - 1
    key, weight = rows[pivot]
    assert lo <= key < hi and not narrowed[2] <= key < narrowed[3]
    if use_reference:
        a, b, c, d, e, f = (reference(rows, req) for req in group)
        assert a == f == (b[0] + 1, b[1] + weight)
        assert c == e and d == (0, 0)


def check():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    labels = set()
    large = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, rows, requests = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in labels
        labels.add(label)
        assert type(rows) is tuple and 1 <= len(rows) <= 4096
        assert type(requests) is tuple and 1 <= len(requests) <= 240
        for row in rows:
            assert type(row) is tuple and len(row) == 2 and all(map(is_i32, row))
        for request in requests:
            assert type(request) is tuple and len(request) == 4
            l, r, lo, hi = request
            assert type(l) is int and type(r) is int and 0 <= l <= r <= len(rows)
            assert is_i32(lo) and is_i32(hi)

        assert len(requests) % 6 == 0
        count = len(requests) // 6
        if label in ("permuted", "recurring"):
            assert len(rows) >= 4000 and len(requests) == 240
            large += 1
            groups = zip(*(requests[i:i + count] for i in range(0, len(requests), count)))
        else:
            groups = (requests[i:i + 6] for i in range(0, len(requests), 6))
        for j, group in enumerate(groups):
            verify_group(rows, group, j in (0, count // 2, count - 1))

        if label in ("ascending", "descending"):
            for l, r, lo, hi in requests[::6]:
                assert rows[l - 1][0] in (lo, hi) or rows[r][0] in (lo, hi)
        expected = {
            "minimum": (1, -2147483648),
            "ceiling": (1, 2147483647),
            "zero_weight": (3, 16),
            "cancellation": (6, 0),
            "wide_sums": (4, -8589934592),
        }
        if label in expected:
            assert reference(rows, requests[0]) == expected[label]
    assert large == 2


if __name__ == "__main__":
    check()
