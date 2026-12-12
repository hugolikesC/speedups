"""Differential checks against a full dense, fully sorted reference."""

from __future__ import annotations

import itertools
import math
import random
import sys

if __package__:
    from .index import SearchStats, SparseVectorIndex
else:
    from index import SearchStats, SparseVectorIndex


def dense_rank(rows, query, dimension, metric):
    """Independent oracle. Materialize every coordinate, including zeros."""
    def vector(values):
        dense = [float(values.get(i, 0)) for i in range(dimension)]
        if metric == "cosine" and any(dense):
            scale = max(map(abs, dense))
            scaled = [x / scale for x in dense]
            norm = math.hypot(*scaled)
            return [x / norm for x in scaled]
        return dense

    q = vector(query)
    results = []
    for i, row in enumerate(rows):
        score = math.fsum(x * y for x, y in zip(vector(row), q))
        results.append((i, score))
    results.sort(key=lambda pair: (-pair[1], pair[0]))
    return results


def rejects(error, operation, *args, **kwargs):
    try:
        operation(*args, **kwargs)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def edge_cases():
    # The first hit appears late in the corpus. Positive, cancelled,
    # missing and negative scores are all interleaved in input order.
    rows = [{2: -4}, {}, {2: 3, 0: -3}, {2: 1}, {0: 1}, {2: -4}, {0: -0.0}]
    q = {2: 1, 0: 1}
    idx = SparseVectorIndex(iter(rows), 3, metric="dot")
    expected = [(3, 1.0), (4, 1.0), (1, 0.0), (2, 0.0), (6, 0.0),
                (0, -4.0), (5, -4.0)]
    assert (len(idx), idx.nnz, idx.metric, idx.dimension) == (7, 6, "dot", 3)
    rows[3].clear()
    for k in range(10):
        assert idx.topk(q, k) == idx.search(q, k) == expected[:k]
    assert idx.search_with_stats(q, 2) == (expected[:2], SearchStats(2, 6, 5, 0))
    assert idx.search_with_stats(q, 4) == (expected[:4], SearchStats(2, 6, 5, 3))
    assert idx.search({}, 2) == [(0, 0.0), (1, 0.0)]
    assert idx.search_with_stats(q, 0) == ([], SearchStats(2, 0, 0, 0))
    assert SparseVectorIndex([]).search({0: 1}) == []
    assert SparseVectorIndex([{}], 0).search({}) == [(0, 0.0)]

    # Unknown features contribute to the cosine norm. Huge keys have no
    # impact on the size of any dense array because the index uses none.
    huge = 10**50
    idx = SparseVectorIndex([{huge: 3}, {}, {huge: -1}])
    assert idx.search({huge: 3, 4: 4}) == [(0, 0.6), (1, 0.0), (2, -0.6)]
    assert idx.search({huge: 3, 4: 4}, 1, "dot") == [(0, 9.0)]
    idx = SparseVectorIndex(({0: -1} if i == 0 else {} for i in range(10_000)))
    assert idx.search_with_stats({0: 1}, 2) == (
        [(1, 0.0), (2, 0.0)], SearchStats(1, 1, 1, 3))
    assert idx.search_with_stats({1: 1}, 2) == (
        [(0, 0.0), (1, 0.0)], SearchStats(1, 0, 0, 2))

    # A naive sum loses the middle term. A neighboring score beats the
    # exact tie by a single binary64 step. Query insertion order varies.
    above_one = math.nextafter(1.0, math.inf)
    rows = [{2: -1e16, 0: 1e16, 1: 1}, {1: above_one}, {0: 1}, {0: 0.5, 1: 0.5}]
    idx = SparseVectorIndex(rows, metric="dot")
    for q in ({0: 1, 1: 1, 2: 1}, {2: 1, 0: 1, 1: 1}):
        assert idx.search(q) == [(1, above_one), (0, 1.0), (2, 1.0), (3, 1.0)]

    tiny = math.ulp(0.0)
    large = sys.float_info.max
    rows = [{0: 1, 1: 2**-25}, {0: 1}, {0: 1, 1: 2**-30},
            {0: tiny}, {0: large, 1: large}, {0: tiny, 1: tiny}, {}]
    idx = SparseVectorIndex(rows, 2)
    for q in ({0: 1}, {0: tiny, 1: tiny}, {0: large, 1: large}):
        assert idx.search(q) == dense_rank(rows, q, 2, "cosine")
    assert idx.search({0: 1}, 3) == [(1, 1.0), (2, 1.0), (3, 1.0)]
    # A product rounded to zero ties a missing row and beats any negative.
    assert SparseVectorIndex([{0: -1}, {0: tiny}, {}]).search({0: tiny}, 3, "dot") == [
        (1, 0.0), (2, 0.0), (0, -tiny)]

    for bad, error in [({True: 1}, TypeError), ({"1": 1}, TypeError),
                       ({-1: 1}, ValueError), ({2: 0}, ValueError),
                       ({0: "1"}, TypeError), ({0: 1j}, TypeError),
                       ({0: math.inf}, ValueError), ({0: math.nan}, ValueError),
                       ([(0, 1)], TypeError)]:
        rejects(error, SparseVectorIndex, [bad], 2)
        rejects(error, idx.search, bad)
    rejects(TypeError, SparseVectorIndex, [], True)
    rejects(ValueError, SparseVectorIndex, [], -1)
    rejects(ValueError, SparseVectorIndex, [], metric="other")
    rejects(ValueError, idx.search, {}, -1)
    rejects(TypeError, idx.search, {}, True)
    rejects(TypeError, idx.search, {}, 0.5)
    rejects(ValueError, idx.search, {}, 1, "other")
    rejects(OverflowError, idx.search, {0: 2}, 1, "dot")
    rejects(OverflowError, idx.search, {0: 1, 1: 1}, 1, "dot")

    # Force the direct-address path at its threshold, including an empty
    # row and an exact cancellation. Ensure the first zero wins the tie.
    rows = [{0: 1, 1: -1, 2: 1, 3: -1}, {}, {0: -2, 2: 1}]
    idx = SparseVectorIndex(rows, 4, "dot")
    q = dict.fromkeys(range(4), 1)
    assert idx.search_with_stats(q, 3) == (
        [(0, 0.0), (1, 0.0), (2, -1.0)], SearchStats(4, 6, 2, 0))
    idx = SparseVectorIndex([{0: large, 1: large}], metric="dot")
    rejects(OverflowError, idx.search, {0: 2, 1: 2})
    rejects(OverflowError, idx.search, {0: 2, 1: -2})
    rejects(OverflowError, idx.search, {0: 1, 1: 1})


def exhaustive():
    # Every ternary 3-vector as both row and query, every possible rank cut.
    rows = [dict(enumerate(values)) for values in itertools.product((-1, 0, 1), repeat=3)]
    idx = SparseVectorIndex(rows, 3)
    comparisons = 0
    for q in rows:
        for metric in ("dot", "cosine"):
            truth = dense_rank(rows, q, 3, metric)
            for k in range(len(rows) + 1):
                assert idx.search(q, k, metric) == truth[:k]
                comparisons += 1
    return comparisons


def differential():
    rng = random.Random(1911)
    choices = [-1e16, -3, -1, -0.0, 0.5, 1, 3, 1e16, 2**-27, 1e-100]

    def sample(d):
        return {j: rng.choice(choices) for j in rng.sample(range(d), rng.randrange(d + 1))}

    comparisons = 0
    for trial in range(64):
        d = rng.choice((0, 1, 3, 9, 25))
        n = rng.randrange(25)
        rows = [sample(d) for _ in range(n)]
        idx = SparseVectorIndex(rows, d if trial % 2 else None)
        for _ in range(4):
            q = sample(d)
            counts = [sum(bool(value and q.get(j)) for j, value in row.items())
                      for row in rows]
            for metric in ("cosine", "dot"):
                truth = dense_rank(rows, q, d, metric)
                for k in (0, 1, 5, n, n + 1):
                    actual, stats = idx.search_with_stats(q, k, metric)
                    assert actual == truth[:k], (trial, rows, q, metric, k, actual, truth)
                    assert stats.query_nnz == sum(map(bool, q.values()))
                    assert stats.postings_visited == (sum(counts) if k else 0)
                    assert stats.rows_scored == (sum(map(bool, counts)) if k else 0)
                    assert stats.zero_candidates_examined <= min(n, k + stats.rows_scored)
                    comparisons += 1
    return comparisons


def frequent_cases():
    tiny = math.ulp(0.0)
    large = sys.float_info.max
    rejects(TypeError, SparseVectorIndex, [], frequent_features=True)
    rejects(ValueError, SparseVectorIndex, [], frequent_features=-1)

    # Distinct extrema in blocks 1, 2, 0 round to the same subnormal.
    # Block 2 can be skipped, but the earlier IDs in block 0 must win.
    for sign in (-1, 1):
        rows = [{0: sign * v} for v in (0.6, 0.9, 0.8) for _ in range(16)]
        idx = SparseVectorIndex(rows, 1, "dot", frequent_features=1)
        hits, stats = idx.search_with_stats({0: sign * tiny}, 3)
        assert hits == [(0, tiny), (1, tiny), (2, tiny)]
        assert stats.rows_scored == 32
        # Missing coordinates and rounded negative zeros tie.
        rows[0] = {}
        rows[1] = {0: sign * 0.125}
        idx = SparseVectorIndex(rows, 1, "dot", frequent_features=1)
        assert idx.search({0: -sign * tiny}, 3) == [(0, 0.0), (1, 0.0), (2, -tiny)]

    # A large negative product in a losing block still has to raise.
    rows = [{1: 1}] * 32 + [{1: -large}]
    idx = SparseVectorIndex(rows, metric="dot", frequent_features=1)
    rejects(OverflowError, idx.search, {1: 2}, 1)
    # The common column belongs in the middle of the ordered sum.
    rows[-1] = {0: large, 1: large, 2: -large}
    idx = SparseVectorIndex(rows, metric="dot", frequent_features=1)
    rejects(OverflowError, idx.search, {2: 1, 1: 1, 0: 1}, 1)
    rows[-1] = {0: 1e16, 1: 2, 2: -1e16}
    idx = SparseVectorIndex(rows, metric="dot", frequent_features=1)
    assert idx.search({2: 1, 1: 1, 0: 1}, 1) == [(32, 2.0)]

    rng = random.Random(70911)
    comparisons = 0
    for trial in range(24):
        n = rng.choice((33, 64, 95, 128))
        rows = []
        for i in range(n):
            row = {2: rng.choice((-3, -1, 1, 3))} if i % 5 or trial % 2 else {}
            if i % 23 == 0:
                row.update({0: 1e16, 4: -1e16})
            if trial % 3 == 0:
                row[3] = rng.choice((-3, -1, 1, 3))
            rows.append(row)
        idx = SparseVectorIndex(rows, 6, frequent_features=2)
        for q in ({2: -1}, {0: 1, 4: 1, 2: 1}, {2: tiny, 5: 1e100}, {2: -1, 3: 2}):
            for metric in ("dot", "cosine"):
                expected = dense_rank(rows, q, 6, metric)
                for k in (1, n // 8, n // 8 + 1, n):
                    actual = idx.search(q, k, metric)
                    assert actual == expected[:k], (trial, q, k, metric, actual, expected)
                    comparisons += 1
    return comparisons


def main():
    if not __debug__:
        raise RuntimeError("run checks without -O")
    edge_cases()
    count = exhaustive() + differential() + frequent_cases()
    print(f"sparse OK, {count} exact dense comparisons plus edge and validation cases")


if __name__ == "__main__":
    main()
