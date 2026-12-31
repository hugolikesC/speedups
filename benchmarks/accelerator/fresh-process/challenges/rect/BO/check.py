"""Validate the public batches without depending on any implementation."""

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(rows, request):
    l, r, lower, upper = request
    count = total = 0
    for key, weight in rows[l:r]:
        if lower <= key < upper:
            count += 1
            total += weight
    return count, total


def check_splits(rows, queries):
    size, extra = divmod(len(queries), 3)
    assert size > 0 and extra == 0
    lower = queries[:size]
    upper = queries[size:2 * size][::-1]
    whole = queries[2 * size:]
    for i, (l, r, a, pivot) in enumerate(lower):
        c = upper[i][3]
        assert a < pivot < c
        assert upper[i] == (l, r, pivot, c)
        assert whole[i] == (l, r, a, c)
    for i in (0, size // 2, size - 1):
        m, u = reference(rows, lower[i])
        n, v = reference(rows, upper[i])
        assert (m + n, u + v) == reference(rows, whole[i])


def check():
    batches = tuple(cases())
    assert len(batches) == 12 and batches == tuple(cases())
    by_label = {}
    for case in batches:
        assert type(case) is tuple and len(case) == 3
        label, rows, queries = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in by_label
        assert type(rows) is tuple and 1 <= len(rows) <= 4096
        assert type(queries) is tuple and 1 <= len(queries) <= 240
        for row in rows:
            assert type(row) is tuple and len(row) == 2
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
        for query in queries:
            assert type(query) is tuple and len(query) == 4
            assert all(type(x) is int for x in query)
            l, r, a, b = query
            assert 0 <= l <= r <= len(rows)
            assert -(2**31) <= a < 2**31 and -(2**31) <= b < 2**31
        by_label[label] = rows, queries

    examples = {
        "max_only": ((0, 0),) * 6,
        "min_only": ((2, 2147483646), (0, 0), (0, 0), (1, 2147483647), (1, -1), (0, 0)),
        "paired_ties": ((3, 9), (2, 0), (5, 9), (1, -3), (0, 0), (0, 0), (3, 9)),
        "wide_totals": ((2, -4294967296), (2, 4294967294), (4, -2), (0, 0), (2, -1), (0, 0)),
        "position_edges": ((4, 86), (2, 40), (5, 87), (3, 168), (1, 4), (1, 16), (0, 0), (1, 256)),
    }
    for label, answers in examples.items():
        rows, queries = by_label[label]
        assert tuple(reference(rows, q) for q in queries) == answers, label

    rows, queries = by_label["zero_plateau"]
    for q in queries:
        l, r, a, b = q
        assert reference(rows, q)[0] == (r - l if a <= 0 < b else 0)

    rows, queries = by_label["sorted_runs"]
    flipped, reverse_queries = by_label["mirrored_runs"]
    assert flipped == rows[::-1]
    assert tuple(reference(rows, q) for q in queries) == tuple(
        reference(flipped, q) for q in reversed(reverse_queries)
    )

    rows, queries = by_label["striped_signs"]
    assert len(queries) == 240
    assert all(reference(rows, q) == (0, 0) for q in queries[3::4])
    check_splits(rows, tuple(q for i, q in enumerate(queries) if i % 4 != 3))

    for label in ("adjacent_keys", "sorted_runs", "dense_limits", "spread_ties"):
        check_splits(*by_label[label])

    for label in ("dense_limits", "spread_ties"):
        rows, queries = by_label[label]
        assert len(rows) >= 4000 and len(set(queries)) == 240
        left = max(q[0] for q in queries)
        right = min(q[1] for q in queries)
        assert right - left >= len(rows) // 2
        # Even their common intersection has multiple rows at each cutoff.
        counts = Counter(k for k, _ in rows[left:right])
        assert all(counts[x] >= 2 for q in queries for x in q[2:])
        assert min(counts) == -(2**31) and max(counts) == 2**31 - 1

    weights = Counter(w for _, w in by_label["dense_limits"][0])
    assert weights[-(2**31)] >= 2 and weights[2**31 - 1] >= 2


if __name__ == "__main__":
    check()
    print("All twelve boundary batches passed.")
