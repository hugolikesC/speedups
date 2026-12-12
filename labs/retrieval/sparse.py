"""Exact, document-at-a-time and posting-at-a-time BM25 search.

Python 3.10+, standard library. Build once for a fixed corpus, then search
from multiple readers. Treat the index and its arrays as immutable.
"""
from __future__ import annotations

import heapq
import math
import operator
import re
import sys
from array import array
from bisect import bisect_left
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

Hit = tuple[int, float]
_WORD = re.compile(r"\w+")
_UINT_MAX = 2**32 - 1
_SCALE = 1 << 22
_GUARD = 1 << 31


def tokenize(text: str) -> list[str]:
    if not isinstance(text, str):
        raise TypeError("documents and queries must be strings")
    return _WORD.findall(text.casefold())


def _key(hit: Hit) -> tuple[float, int]:
    return -hit[1], hit[0]


def _top(items, k: int) -> list[Hit]:
    return heapq.nsmallest(k, items, key=_key)


def _finish(hits: list[Hit], k: int) -> list[Hit]:
    """Fill with the earliest zero scores. k is already clipped to N."""
    if len(hits) < k:
        seen = {doc for doc, _ in hits}
        # There are at least k-len(seen) unused IDs among the first k.
        for doc in range(k):
            if doc not in seen:
                hits.append((doc, 0.0))
                if len(hits) == k:
                    break
    return hits


@dataclass(slots=True)
class _Blocks:
    offsets: array
    maxima: array


@dataclass(slots=True)
class Posting:
    ids: array
    impacts: array
    head: tuple[Hit, ...]
    blocks: _Blocks | None
    packed: int | None
    peak: int

    def lookup(self, doc: int) -> float:
        pos = bisect_left(self.ids, doc)
        if pos < len(self.ids) and self.ids[pos] == doc:
            return self.impacts[pos]
        return 0.0


@dataclass(slots=True)
class SearchStats:
    """Logical work counters. Bounds and head reads are separate from scoring."""
    plan: str = "empty"
    query_terms: int = 0
    total_postings: int = 0
    scored_docs: int = 0
    score_adds: int = 0
    lookups: int = 0
    blocks_examined: int = 0
    blocks_scored: int = 0
    packed_terms: int = 0
    packed_comparisons: int = 0


def _block_data(ids: array, impacts: array, width: int, count: int) -> _Blocks:
    offsets = array("I", [0]) * (count + 1)
    maxima = array("d", [0.0]) * count
    for doc, value in zip(ids, impacts):
        block = doc // width
        offsets[block + 1] += 1
        if value > maxima[block]:
            maxima[block] = value
    for i in range(count):
        offsets[i + 1] += offsets[i]
    return _Blocks(offsets, maxima)


def _posting(ids: array, impacts: array, *, n: int, width: int, head: int,
             packed: bool, accelerators: bool = True) -> Posting:
    """Derive optional query accelerators from sorted document impacts."""
    df = len(ids)
    if head >= df:
        best = sorted(zip(ids, impacts), key=_key)
    else:
        best = _top(zip(ids, impacts), head)
    block_count = (n + width - 1) // width
    blocks = (_block_data(ids, impacts, width, block_count)
              if accelerators and df >= 2 * block_count else None)

    # Only common terms get a 32-bit lane per document. Each lane is a
    # rounded-down weight, used solely to reject impossible winners.
    lanes = None
    peak = 0
    if accelerators and packed and n >= 256 and 16 * df >= n and ids.itemsize == 4:
        maximum = best[0][1] if best else max(impacts)
        if maximum < _GUARD / _SCALE:
            peak = int(maximum * _SCALE)
            codes = array("I", [0]) * n
            for doc, weight in zip(ids, impacts):
                codes[doc] = int(weight * _SCALE)
            if sys.byteorder != "little":
                codes.byteswap()
            lanes = int.from_bytes(codes, "little")
    return Posting(ids, impacts, tuple(best), blocks, lanes, peak)


def _accumulate(postings: list[Posting]) -> dict[int, float]:
    scores: dict[int, float] = {}
    get = scores.get
    for p in postings:
        for doc, impact in zip(p.ids, p.impacts):
            scores[doc] = get(doc, 0.0) + impact
    return scores


class SparseBM25:
    """A static BM25 index. Document IDs are zero-based corpus positions.

    search() uses binary64 scores, counts each query word once, and returns
    (document ID, score) pairs ordered by descending score then ascending ID.
    Zero-score documents fill the result up to min(k, corpus size).
    """

    def __init__(self, documents: Iterable[str], *, k1: float = 1.2,
                 b: float = 0.75, block_size: int = 64, head_size: int = 16,
                 packed: bool = True):
        self._build(documents, k1, b, block_size, head_size, packed, None)

    def _build(self, documents: Iterable[str], k1: float, b: float,
               block_size: int, head_size: int, packed: bool,
               wanted: set[str] | None) -> None:
        try:
            k1, b = float(k1), float(b)
        except OverflowError as error:
            raise ValueError("BM25 parameters must be finite") from error
        if not math.isfinite(k1) or k1 < 0 or not 0.0 <= b <= 1.0:
            raise ValueError("k1 must be finite and nonnegative, b in [0,1]")
        width, head = operator.index(block_size), operator.index(head_size)
        if width < 1 or head < 0:
            raise ValueError("block_size must be positive and head_size nonnegative")
        if isinstance(documents, (str, bytes)):
            raise TypeError("expected an iterable of document strings")
        columns: dict[str, tuple[array, array]] = {}
        lengths = array("Q")
        total = 0
        single = next(iter(wanted)) if wanted and len(wanted) == 1 else None
        for doc, text in enumerate(documents):
            if doc >= _UINT_MAX:
                raise OverflowError("corpus exceeds the 32-bit ID limit")
            words = tokenize(text)
            lengths.append(len(words))
            total += len(words)
            if wanted is None:
                counts = Counter(words)
            elif single is not None:
                tf = words.count(single)
                counts = {single: tf} if tf else {}
            else:
                counts = {}
                for term in words:
                    if term in wanted:
                        counts[term] = counts.get(term, 0) + 1
            for term, tf in counts.items():
                column = columns.get(term)
                if column is None:
                    columns[term] = column = array("I"), array("d")
                column[0].append(doc)
                column[1].append(tf)

        n = len(lengths)
        self._configure(n, k1=k1, b=b, width=width, head=head, packed=packed)
        self.avgdl = avg = total / n if total else 1.0
        norms = array("d", (k1 * (1.0 - b + b * length / avg)
                            for length in lengths))
        if not all(map(math.isfinite, norms)):
            raise ValueError("nonfinite BM25 normalization")
        self.postings: dict[str, Posting] = {}
        self.nnz = 0
        for term, (ids, impacts) in columns.items():
            df = len(ids)
            self.nnz += df
            idf = math.log1p((n - df + 0.5) / (df + 0.5))
            for i, doc in enumerate(ids):
                tf = impacts[i]
                weight = idf * (tf * (k1 + 1.0) / (tf + norms[doc]))
                if not math.isfinite(weight) or weight <= 0:
                    raise ValueError("nonfinite or nonpositive BM25 impact")
                impacts[i] = weight
            self.postings[term] = _posting(
                ids, impacts, n=n, width=width, head=head, packed=packed,
                accelerators=wanted is None,
            )

    def _configure(self, n: int, *, k1: float, b: float, width: int,
                   head: int, packed: bool) -> None:
        self.n, self.k1, self.b = n, k1, b
        self.block_size, self.head_size = width, head
        self.nblocks = (n + width - 1) // width
        self.packed = bool(packed)
        self._lanes: tuple[int, int] | None = None

    def terms(self, query: str) -> list[str]:
        """Distinct known query words in the exact scoring order."""
        postings = self.postings
        return sorted((t for t in set(tokenize(query)) if t in postings),
                      key=lambda t: (len(postings[t].ids), t))

    def _limit(self, k: int) -> int:
        k = operator.index(k)
        if k < 0:
            raise ValueError("k must be nonnegative")
        return min(k, self.n)

    def search(self, query: str, k: int = 5) -> list[Hit]:
        return self._search(query, self._limit(k), None)

    def explain(self, query: str, k: int = 5) -> tuple[list[Hit], SearchStats]:
        """Run the same plan and return logical work counters as well."""
        audit = SearchStats()
        return self._search(query, self._limit(k), audit), audit

    def search_unpruned(self, query: str, k: int = 5) -> list[Hit]:
        """Straight inverted-index baseline, with no ranked heads or bounds."""
        k = self._limit(k)
        terms = self.terms(query)
        if not k:
            return []
        scores = _accumulate([self.postings[t] for t in terms])
        return _finish(_top(scores.items(), k), k)

    def _search(self, query: str, k: int, audit: SearchStats | None) -> list[Hit]:
        terms = self.terms(query)
        if not k or not terms:
            return [(i, 0.0) for i in range(k)]
        if len(terms) == 1:
            p = self.postings[terms[0]]
            if audit is not None:
                audit.query_terms = 1
                audit.total_postings = len(p.ids)
            if k <= len(p.head) or len(p.head) == len(p.ids):
                if audit is not None:
                    audit.plan = "head"
                return _finish(list(p.head[:k]), k)
            if audit is not None:
                audit.plan = "single"
                audit.scored_docs = len(p.ids)
            return _finish(_top(zip(p.ids, p.impacts), k), k)

        cols = [self.postings[t] for t in terms]
        total = sum(len(p.ids) for p in cols)
        if audit is not None:
            audit.query_terms = len(cols)
            audit.total_postings = total

        # For skewed queries, bound all documents outside a small prefix.
        # Every matched weight is positive. The kth highest single-term
        # weight is therefore a lower bound for the full kth score.
        cut = self._prefix(cols, k, total) if k <= self.head_size and total > 32 else 0
        if cut and sum(len(p.ids) for p in cols[:cut]) <= max(16, total // 128):
            return self._selective(cols, cut, k, audit)

        if self.packed and self.n >= 256 and k * 64 <= self.n and total >= self.n // 4:
            ranked = self._packed(cols, k, audit)
            if ranked is not None:
                return ranked
        if cut:
            return self._selective(cols, cut, k, audit)

        # All-dense queries benefit from per-block upper bounds. Sparse or
        # unusually long queries fall back to a linear postings traversal.
        if all(p.blocks is not None for p in cols) and total > 2 * self.block_size:
            return self._blocked(cols, k, audit)
        scores = _accumulate(cols)
        if audit is not None:
            audit.plan = "postings"
            audit.scored_docs = len(scores)
            audit.score_adds = total
        return _finish(_top(scores.items(), k), k)

    @staticmethod
    def _prefix(cols: list[Posting], k: int, total: int) -> int:
        # Inspect at most a few possible cuts to bound planning overhead.
        limit = total // (2 + len(cols))
        if len(cols[0].ids) > limit:
            return 0
        lower = max((p.head[k - 1][1] for p in cols if len(p.head) >= k),
                    default=0.0)
        size = 0
        for cut in range(1, min(len(cols), 17)):
            size += len(cols[cut - 1].ids)
            if size > limit:
                return 0
            # For a one-term suffix its precomputed first k hits are
            # sufficient, even if the bound would have tied the cutoff.
            if len(cols) == cut + 1:
                return cut
            upper = 0.0
            for p in cols[cut:]:
                upper += p.head[0][1]
                if upper >= lower:
                    break
            if upper < lower:  # equality alone cannot reject ties
                return cut
        return 0

    @staticmethod
    def _selective(cols: list[Posting], cut: int, k: int,
                   audit: SearchStats | None) -> list[Hit]:
        scores = _accumulate(cols[:cut])
        if audit is not None:
            audit.plan = "selective"
            audit.scored_docs = len(scores)
            audit.score_adds = sum(len(p.ids) for p in cols[:cut])
            audit.lookups = len(scores) * (len(cols) - cut)
        for p in cols[cut:]:
            for doc in scores:
                value = p.lookup(doc)
                if value:
                    scores[doc] += value
                    if audit is not None:
                        audit.score_adds += 1
        if len(cols) == cut + 1:
            for doc, score in cols[-1].head[:k]:
                scores.setdefault(doc, score)
        return _finish(_top(scores.items(), k), k)

    def _packed(self, cols: list[Posting], k: int,
                audit: SearchStats | None) -> list[Hit] | None:
        """Select candidates with integer lanes, then score in binary64."""
        dense = [p for p in cols if p.packed is not None]
        sparse = [p for p in cols if p.packed is None]
        sparse_size = sum(len(p.ids) for p in sparse)
        if not dense or sparse_size > max(16, self.n // 32):
            return None
        upper = sum(p.peak for p in dense)
        if upper + len(dense) >= _GUARD or upper <= len(dense):
            return None
        # The upper bound ensures no carry from one document into the next.
        # Subtracting a threshold cannot borrow across lanes either.
        # Prepare these immutable masks only for actual dense queries.
        if self._lanes is None:
            ones = int.from_bytes(b"\x01\x00\x00\x00" * self.n, "little")
            self._lanes = ones, ones << 31
        ones, guards = self._lanes
        guarded = sum(p.packed for p in dense) | guards
        lo, hi = 0, upper + 1
        target = max(12, 2 * k)
        if audit is not None:
            audit.packed_terms = len(dense)
        for _ in range(16):
            if hi - lo <= 1:
                break
            mid = (lo + hi) // 2
            mask = (guarded - mid * ones) & guards
            count = mask.bit_count()
            if audit is not None:
                audit.packed_comparisons += 1
            if count < k:
                hi = mid
            else:
                lo = mid
                if count <= target:
                    break

        # lo/scale bounds the kth score below. For a document with dense
        # lane sum Q and no sparse hits, (Q + len(dense))/scale bounds
        # its score above. Retain equality so an earlier ID can win a tie.
        threshold = lo - len(dense)
        if threshold <= 0:
            return None
        mask = (guarded - threshold * ones) & guards
        if audit is not None:
            audit.packed_comparisons += 1
        if mask.bit_count() > max(3 * k, self.n // 32):
            return None  # many candidates, e.g. a large tie
        bits = mask.to_bytes(4 * self.n, "little")
        candidates = {doc for p in sparse for doc in p.ids}
        pos = bits.find(b"\x80")
        while pos != -1:
            candidates.add(pos // 4)
            pos = bits.find(b"\x80", pos + 1)
        if audit is not None:
            audit.plan = "packed"
            audit.scored_docs = len(candidates)
            audit.lookups = len(cols) * len(candidates)
        hits = []
        for doc in candidates:
            score = 0.0
            for p in cols:
                weight = p.lookup(doc)
                score += weight
                if audit is not None and weight:
                    audit.score_adds += 1
            hits.append((doc, score))
        return _top(hits, k)

    def _blocked(self, cols: list[Posting], k: int,
                 audit: SearchStats | None) -> list[Hit]:
        width = self.block_size
        uppers = [0.0] * self.nblocks
        for p in cols:
            for block, weight in enumerate(p.blocks.maxima):
                uppers[block] += weight
        order = sorted(range(self.nblocks), key=uppers.__getitem__, reverse=True)
        # Heap entries use the exact inverse of output order. The root
        # is the worst retained hit, including its ID on a score tie.
        heap: list[tuple[float, int]] = []
        if audit is not None:
            audit.plan = "blocks"
            audit.blocks_examined = self.nblocks
        for block in order:
            start = block * width
            if not uppers[block] or (len(heap) == k and (uppers[block], -start) <= heap[0]):
                break
            scores = [0.0] * min(width, self.n - start)
            if audit is not None:
                audit.blocks_scored += 1
            for p in cols:
                offsets = p.blocks.offsets
                lo, hi = offsets[block], offsets[block + 1]
                ids, impacts = p.ids, p.impacts
                for i in range(lo, hi):
                    scores[ids[i] - start] += impacts[i]
                if audit is not None:
                    audit.score_adds += hi - lo
            for i, score in enumerate(scores):
                if not score:
                    continue
                if audit is not None:
                    audit.scored_docs += 1
                item = score, -start - i
                if len(heap) < k:
                    heapq.heappush(heap, item)
                elif item > heap[0]:
                    heapq.heapreplace(heap, item)
        return _finish([(-i, s) for s, i in sorted(heap, reverse=True)], k)


class _BatchIndex(SparseBM25):
    """Never expose or persist this restricted vocabulary as a complete index."""

    def __init__(self, documents, wanted, k1, b):
        self._build(documents, k1, b, 64, 0, False, wanted)


def search_batch(documents: Iterable[str], queries: Iterable[str], k: int = 5,
                 *, k1: float = 1.2, b: float = 0.75) -> list[list[Hit]]:
    """Search a corpus once for a known batch without indexing other tokens.

    Every word contributes to the document length and corpus mean. Only
    terms that can contribute a score need counts or posting lists.
    """
    if isinstance(queries, (str, bytes)):
        raise TypeError("expected an iterable of query strings")
    requests = list(queries)
    wanted = {word for query in requests for word in tokenize(query)}
    k = operator.index(k)
    if k < 0:
        raise ValueError("k must be nonnegative")
    if not requests:
        return []
    index = _BatchIndex(documents, wanted, k1, b)
    return [index.search(query, k) for query in requests]
