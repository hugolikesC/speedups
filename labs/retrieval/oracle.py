"""Exact BM25 reference implementation with a full document scan.

Only the Python standard library is needed. Preparation caches the score
contribution of every term in each document, so queries measure retrieval
without repeating tokenization or document statistics.
"""

import math
import re
from collections import Counter
from collections.abc import Iterable, Iterator
from heapq import heapify, heapreplace
from operator import index, itemgetter

_words = re.compile(r"\w+").findall
_by_score = itemgetter(1)


def _many_scores(rows: list[dict[str, float]], terms: list[str]) -> Iterator[float]:
    for row in rows:
        score = 0.0
        lookup = row.get
        for term in terms:
            score += lookup(term, 0.0)
        yield score


class BruteBM25:
    """Score unique query terms in increasing (document frequency, term) order."""

    def __init__(
        self, documents: Iterable[str], *, k1: float = 1.2, b: float = 0.75
    ) -> None:
        try:
            k1, b = float(k1), float(b)
        except OverflowError as error:
            raise ValueError("BM25 parameters must be finite") from error
        if not math.isfinite(k1) or k1 < 0.0 or not 0.0 <= b <= 1.0:
            raise ValueError("BM25 requires finite k1 >= 0 and 0 <= b <= 1")

        if isinstance(documents, (str, bytes)):
            raise TypeError("expected an iterable of document strings")
        self._rows: list[dict[str, float]] = []
        lengths = []
        df: Counter[str] = Counter()
        for document in documents:
            if not isinstance(document, str):
                raise TypeError("documents must be strings")
            tokens = _words(document.casefold())
            row = dict(Counter(tokens))
            self._rows.append(row)
            lengths.append(len(tokens))
            df.update(row.keys())

        n = len(self._rows)
        total_tokens = sum(lengths)
        avg = total_tokens / n if total_tokens else 1.0
        idf = {
            term: math.log1p((n - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }
        self._df = dict(df)
        for row, length in zip(self._rows, lengths):
            norm = k1 * (1.0 - b + b * length / avg)
            if not math.isfinite(norm):
                raise ValueError("nonfinite BM25 length normalization")
            for term, tf in row.items():
                impact = idf[term] * (tf * (k1 + 1.0) / (tf + norm))
                if not math.isfinite(impact) or impact <= 0.0:
                    raise ValueError("nonfinite or nonpositive BM25 term impact")
                row[term] = impact

    def search(self, query: str, k: int = 5) -> list[tuple[int, float]]:
        """Return the best k (zero-based document ID, score) pairs, including zeros."""
        k = index(k)
        if k < 0:
            raise ValueError("k must be nonnegative")
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        rows = self._rows
        n = len(rows)
        k = min(k, n)
        if k == 0:
            return []
        df = self._df
        terms = sorted(
            {word for word in _words(query.casefold()) if word in df},
            key=lambda word: (df[word], word),
        )
        if not terms:
            return [(i, 0.0) for i in range(k)]

        # Unroll the two shortest shapes to minimize per-document overhead.
        if len(terms) == 1:
            term = terms[0]
            scores = (row.get(term, 0.0) for row in rows)
        elif len(terms) == 2:
            x, y = terms
            scores = (row.get(x, 0.0) + row.get(y, 0.0) for row in rows)
        else:
            scores = _many_scores(rows, terms)

        if k == 1:
            return [max(enumerate(scores), key=_by_score)]
        if k * 2 >= n:
            return sorted(enumerate(scores), key=_by_score, reverse=True)[:k]

        # The worst winner is first. Equal later scores lose by document ID.
        heap = [(next(scores), -i) for i in range(k)]
        heapify(heap)
        cutoff = heap[0][0]
        for i, score in enumerate(scores, start=k):
            if score > cutoff:
                heapreplace(heap, (score, -i))
                cutoff = heap[0][0]
        heap.sort(reverse=True)
        return [(-neg_id, score) for score, neg_id in heap]
