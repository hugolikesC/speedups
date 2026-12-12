"""Inverted postings with an implicit zero-score tier. Python 3.10+."""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from numbers import Real

Vector = Mapping[int, float]
Result = list[tuple[int, float]]


@dataclass(frozen=True, slots=True)
class SearchStats:
    """Counts for one call. No mutable query state is stored on the index."""

    query_nnz: int
    postings_visited: int
    rows_scored: int
    zero_candidates_examined: int


def _count(value: int, label: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{label} must be an integer")
    if value < 0:
        raise ValueError(f"{label} must be nonnegative")
    return value


def _metric(name: str) -> str:
    if name not in ("dot", "cosine"):
        raise ValueError("metric must be 'dot' or 'cosine'")
    return name


def _entries(row: Vector, dimension: int | None) -> list[tuple[int, float]]:
    if not isinstance(row, Mapping):
        raise TypeError("each vector must map feature IDs to real numbers")
    entries = []
    for feature, weight in row.items():
        _count(feature, "feature ID")
        if dimension is not None and feature >= dimension:
            raise ValueError("feature ID outside the configured dimension")
        if not isinstance(weight, (float, int, Real)):
            raise TypeError("each weight must be a real number")
        value = float(weight)
        if not math.isfinite(value):
            raise ValueError("each weight must be finite")
        if value:
            entries.append((feature, value))
    entries.sort()
    return entries


def _unit(values: list[tuple[int, float]]) -> list[float]:
    # The largest absolute coordinate becomes 1. This handles subnormal
    # vectors and cases where an unscaled Euclidean norm would overflow.
    if not values:
        return []
    scale = max(abs(x) for _, x in values)
    scaled = [x / scale for _, x in values]
    norm = math.hypot(*scaled)
    return [x / norm for x in scaled]


def _select(scores: dict[int, float], size: int, k: int) -> tuple[Result, int]:
    # Only the first k nonzero rows can matter. A tuple enforces insertion
    # order on every tie, even when the posting traversal was out of order.
    best = heapq.nsmallest(k, ((-s, i) for i, s in scores.items() if s))
    out = []
    for negated, i in best:
        if negated >= 0:
            break
        out.append((i, -negated))
    if len(out) == k:
        return out, 0

    positives = len(out)
    # This prefix has length at most k + len(scores). It also includes rows
    # with overlap whose signed terms cancelled exactly or rounded to zero.
    for i in range(size):
        if not scores.get(i):
            out.append((i, 0.0))
            if len(out) == k:
                return out, i + 1

    need = k - len(out)
    out.extend((i, -s) for s, i in best[positives:positives + need])
    return out, size


class SparseVectorIndex:
    """Read-only search index for mappings of nonnegative integer IDs to weights.

    Rows are numbered in input order, starting at zero. Both metrics are
    indexed once. With dimension=None, any nonnegative feature ID is legal.
    """

    __slots__ = ("_dimension", "_metric", "_size", "_nnz", "_postings", "_frequent")

    def __init__(self, vectors: Iterable[Vector], dimension: int | None = None,
                 metric: str = "cosine", *, frequent_features: int = 0):
        _count(frequent_features, "frequent_features")
        self._dimension = None if dimension is None else _count(dimension, "dimension")
        self._metric = _metric(metric)
        self._size = self._nnz = 0
        # Posting triples are (row ID, raw weight, unit-vector weight).
        posts: dict[int, list[tuple[int, float, float]]] = {}
        for i, row in enumerate(vectors):
            entries = _entries(row, self._dimension)
            for (feature, raw), unit in zip(entries, _unit(entries)):
                posts.setdefault(feature, []).append((i, raw, unit))
            self._size += 1
            self._nnz += len(entries)
        self._postings = posts
        self._frequent = {}
        if frequent_features:
            ids = heapq.nlargest(
                frequent_features, (j for j, col in posts.items() if 2 * len(col) >= self._size),
                key=lambda j: (len(posts[j]), -j))
            self._frequent = {j: _Frequent(posts[j], self._size) for j in ids}

    def __len__(self) -> int:
        return self._size

    @property
    def nnz(self) -> int:
        """Total count of nonzero input coordinates."""
        return self._nnz

    @property
    def dimension(self) -> int | None:
        return self._dimension

    @property
    def metric(self) -> str:
        return self._metric

    def search(self, query: Vector, k: int = 10, metric: str | None = None) -> Result:
        """Return up to k (row ID, score) pairs in descending score order."""
        return self.search_with_stats(query, k, metric)[0]

    topk = search

    def search_with_stats(self, query: Vector, k: int = 10,
                          metric: str | None = None) -> tuple[Result, SearchStats]:
        k = min(_count(k, "k"), self._size)
        use_cosine = (self._metric if metric is None else _metric(metric)) == "cosine"
        entries = _entries(query, self._dimension)
        if not k:
            return [], SearchStats(len(entries), 0, 0, 0)
        if use_cosine:
            # Unseen features still contribute to the query norm.
            entries = [(feature, u) for (feature, _), u in zip(entries, _unit(entries))]

        weight = 2 if use_cosine else 1
        visited = 0
        groups = []
        plan = None
        for feature, q in entries:
            postings = self._postings.get(feature)
            if postings:
                visited += len(postings)
                groups.append((q, postings))
                if self._frequent and feature in self._frequent:
                    plan = self._frequent[feature]

        if plan and k <= self._size // 8 and visited - len(plan.column) <= self._size // 8:
            return plan.search(groups, weight, k, len(entries), visited)
        if visited >= 2 * self._size:
            result, touched = _grouped(groups, weight, self._size, k)
            return result, SearchStats(len(entries), visited, touched, 0)
        scores = _sparse(groups, weight)
        result, examined = _select(scores, self._size, k)
        return result, SearchStats(len(entries), visited, len(scores), examined)


Groups = list[tuple[float, list[tuple[int, float, float]]]]


def _grouped(groups: Groups, weight: int, size: int, k: int) -> tuple[Result, int]:
    # At least two posting visits per corpus row on average. Direct row
    # addressing avoids repeated accumulator hash lookups at high overlap.
    terms: list[list[float]] = [[] for _ in range(size)]
    for q, postings in groups:
        for posting in postings:
            terms[posting[0]].append(q * posting[weight])

    # Ranking every row in order here includes zeros at no extra scan cost.
    # At equal scores only an earlier ID could improve the heap.
    touched = 0
    heap = []
    for i, row in enumerate(terms):
        if row:
            touched += 1
            try:
                score = math.fsum(row)
            except ValueError as exc:  # products overflowed to opposing infinities
                raise OverflowError("nonfinite dot product term") from exc
            if not math.isfinite(score):
                raise OverflowError("nonfinite dot product term")
        else:
            score = 0.0
        if len(heap) < k:
            heapq.heappush(heap, (score, -i))
        elif score > heap[0][0]:
            heapq.heapreplace(heap, (score, -i))
    return [(-neg_i, s) for s, neg_i in sorted(heap, reverse=True)], touched


def _sparse(groups: Groups, weight: int) -> dict[int, float]:
    # Most sparse hits use only one term. Store the scalar directly and
    # allocate a list on the second hit. Never add rounded partial sums.
    singles: dict[int, float] = {}
    multiple: dict[int, list[float]] = {}
    for q, postings in groups:
        for posting in postings:
            i = posting[0]
            term = q * posting[weight]
            if not math.isfinite(term):
                raise OverflowError("nonfinite dot product term")
            previous = singles.get(i)
            if previous is None:
                singles[i] = term
            else:
                terms = multiple.get(i)
                if terms is None:
                    multiple[i] = [previous, term]
                else:
                    terms.append(term)
    for i, terms in multiple.items():
        singles[i] = math.fsum(terms)
    return singles


class _Frequent:
    """Block bounds for a query dominated by a single frequent feature."""

    __slots__ = ("column", "rows", "limit", "orders")
    WIDTH = 16

    def __init__(self, column, size):
        self.column = column
        if len(column) == size:
            self.rows = column
        else:
            self.rows = [None] * size
            for posting in column:
                self.rows[posting[0]] = posting
        self.limit = max(abs(p[1]) for p in column)
        self.orders = []
        for weight in (1, 2):
            upper, lower = [], []
            for start in range(0, size, self.WIDTH):
                block = self.rows[start:start + self.WIDTH]
                values = [p[weight] if p else 0.0 for p in block]
                upper.append((max(values), start))
                lower.append((min(values), start))
            self.orders.append(sorted(upper, key=lambda item: item[0], reverse=True))
            self.orders.append(sorted(lower))

    def search(self, groups, weight, k, nnz, visited):
        # Every row hit by any other feature is an exception. Compute all
        # of these in canonical feature order, including the frequent term.
        exceptions = {p[0]: [] for _, col in groups if col is not self.column for p in col}
        visited -= len(self.column)
        for v, col in groups:
            if col is self.column:
                q = v
                # A skipped product must still trigger dot overflow.
                if weight == 1 and not math.isfinite(q * self.limit):
                    raise OverflowError("nonfinite dot product term")
                for i, terms in exceptions.items():
                    p = self.rows[i]
                    if p:
                        terms.append(q * p[weight])
                        visited += 1
            else:
                for p in col:
                    term = v * p[weight]
                    if not math.isfinite(term):
                        raise OverflowError("nonfinite dot product term")
                    exceptions[p[0]].append(term)

        heap = heapq.nlargest(k, ((math.fsum(terms), -i)
                                for i, terms in exceptions.items()))
        heapq.heapify(heap)
        scored, absent = len(exceptions), 0
        # The remaining rows have a single rounded product or zero.
        # Monotonicity orders the bounds. Distinct extrema can round to
        # the same product, so an equality may skip only its own block.
        for extreme, start in self.orders[2 * (weight - 1) + int(q < 0)]:
            if len(heap) == k:
                bound = q * extreme
                if bound < heap[0][0]:
                    break
                if bound == heap[0][0] and -start <= heap[0][1]:
                    continue
            for i in range(start, min(start + self.WIDTH, len(self.rows))):
                if i in exceptions:
                    continue
                p = self.rows[i]
                if p:
                    score = q * p[weight] or 0.0
                    visited += 1
                    scored += 1
                else:
                    score = 0.0
                    absent += 1
                pair = score, -i
                if len(heap) < k:
                    heapq.heappush(heap, pair)
                elif pair > heap[0]:
                    heapq.heapreplace(heap, pair)
        return ([(-neg_i, s) for s, neg_i in sorted(heap, reverse=True)],
                SearchStats(nnz, visited, scored, absent))
