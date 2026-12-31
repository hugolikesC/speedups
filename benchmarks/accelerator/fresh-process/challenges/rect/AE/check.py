"""Shape checks, direct examples and an order-preserving change of keys."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def direct(rows, requests):
    answers = []
    for l, r, lo, hi in requests:
        count = total = 0
        for key, weight in rows[l:r]:
            if lo <= key < hi:
                count += 1
                total += weight
        answers.append((count, total))
    return tuple(answers)


def shapes():
    first = tuple(cases())
    assert first == tuple(cases()) and len(first) == 12
    result = {}
    for triple in first:
        assert type(triple) is tuple and len(triple) == 3
        label, rows, requests = triple
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in result
        assert type(rows) is tuple and len(rows) <= 4096
        assert type(requests) is tuple and len(requests) <= 240
        for row in rows:
            assert type(row) is tuple and len(row) == 2
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
        for query in requests:
            assert type(query) is tuple and len(query) == 4
            assert all(type(x) is int for x in query)
            l, r, lo, hi = query
            assert 0 <= l <= r <= len(rows)
            assert -(2**31) <= lo < 2**31 and -(2**31) <= hi < 2**31
        assert len({key for key, _ in rows}) <= 11
        assert sum(abs(key) > 7 for key, _ in rows) <= 4
        result[label] = rows, requests
    return result


def examples(batch):
    low, high = -(2**31), 2**31 - 1
    zero = (0, 0)
    for name in ("no_rows", "no_filters", "top_excluded", "all_empty"):
        assert direct(*batch[name]) == (zero,) * len(batch[name][1])
    assert direct(*batch["bottom_included"]) == ((1, low), (1, low), zero, zero, zero)
    assert direct(*batch["cancelled_group"]) == (
        (2, 2 * high), (5, 0), (2, 0), (2, -2 * high), (6, low),
        (1, low), zero, zero, zero, (5, 0))
    assert direct(*batch["empty_key_gaps"]) == (zero, zero, (1, 9), (1, -9), zero, zero)
    assert direct(*batch["one_match"]) == (zero,) * 117 + ((1, high),) + (zero,) * 121
    rows, queries = batch["adjacent_outliers"]
    selected = tuple(q for q in queries if q[:2] == (511, 513))
    assert direct(rows, selected)[:4] == ((2, -1), zero, (1, low), (1, high))
    rows, queries = batch["heavy_plateau"]
    assert direct(rows, queries[:1]) == ((3581, 3581 * high),)


def check_twins(batch):
    rows, queries = batch["compact_control"]
    wide, filters = batch["stretched_edges"]
    assert len(rows) == len(wide) == 4096 and len(queries) == len(filters) == 240
    keys = sorted({k for k, _ in rows})
    spread = sorted({k for k, _ in wide})
    assert len(keys) == len(spread) == 11
    assert spread[-1] - spread[0] == 2**32 - 1
    rename = dict(zip(keys, spread))
    assert wide == tuple((rename[k], w) for k, w in rows)
    assert filters == tuple((l, r, rename[a], rename[b]) for l, r, a, b in queries)
    assert direct(rows, queries[::7]) == direct(wide, filters[::7])


if __name__ == "__main__":
    batch = shapes()
    examples(batch)
    check_twins(batch)
    print("All 12 case shapes, reference examples and key relabeling checks passed.")
