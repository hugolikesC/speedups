"""Combine native change detection and ordered IDs for complete word snapshots."""
from __future__ import annotations

from pathlib import Path

from . import fastdiff, fasttop, words

__all__ = ("build", "load")


def build(directory: str | Path) -> tuple[Path, Path]:
    """Compile both optional backends into a new or empty directory."""
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("choose an empty output directory")
    return fastdiff.build(root / "diff"), fasttop.build(root / "top")


def _walk(old, view, new, gaps, find_bounds, aligned, a, b, p, q, depth):
    first, last = a, b
    a, b, p, q = find_bounds(old, new, a, b, p, q)
    if a == b and p == q:
        return
    # Restore token boundaries even for a zero-width insertion. Equal
    # fragments charge equal offsets on the old and new sides.
    left = words._start(old, first, a)
    p -= a - left
    a = left
    if b < last:
        separator = words._BREAK.search(old, b, last)
        right = separator.end() if separator else last
        q += right - b
        b = right

    # An unchanged separator can split a replacement into independent
    # subproblems. With repeated paragraphs the first occurrence may be
    # distant. Try the same relative position before searching the whole
    # interval. Any verified occurrence remains correct.
    if depth < 2 and min(b - a, q - p) >= 1536:
        for center in ((a + b) // 2, (3 * a + b) // 4):
            separator = words._BREAK.search(old, center - 48, center + 48)
            if separator is None:
                continue
            probe = view[center - 96:center + 96]
            at = p + center - a - 96
            if not (aligned and new.startswith(probe, at, q)):
                at = new.find(probe, p, q)
            if at >= 0:
                i = separator.end()
                j = at + 96 + i - center
                _walk(old, view, new, gaps, find_bounds, aligned, a, i, p, j, depth + 1)
                _walk(old, view, new, gaps, find_bounds, aligned, i, b, j, q, depth + 1)
                return
    gaps.append((a, b, p, q))


def _plan(old, new, find_bounds, aligned):
    if find_bounds is None:
        return words._plan(old, new)
    if min(len(old), len(new)) < 128:
        return None
    gaps = []
    _walk(old, memoryview(old), new, gaps, find_bounds, aligned, 0, len(old), 0, len(new), 0)
    cost = sum(b - a + q - p for a, b, p, q in gaps)
    return gaps if 2 * cost <= len(new) else None


def load(diff_path, top_path, *, aligned=True, native_top=True, native_diff=True):
    """Return a WordRanking class bound to the requested trusted libraries.

    With defaults, pass the two paths returned by build(). A disabled
    backend ignores its path, which may be None. The pure gap planner
    retains the original block search, irrespective of aligned.
    """
    if any(type(flag) is not bool for flag in (aligned, native_top, native_diff)):
        raise TypeError("aligned, native_top and native_diff must be booleans")
    find_bounds = fastdiff.load(diff_path).bounds if native_diff else None
    make = fasttop.load(top_path) if native_top else words.TopK

    class WordRanking(words.WordRanking):
        """Track word frequencies with a fixed vocabulary, as in speedups.words."""

        __slots__ = ()

        def _reset(self, document, counts):
            initial = tuple(map(counts.__getitem__, self._vocabulary))
            ranking = make(initial, self._k)
            answer = ranking.apply(())
            self._cache = document, list(initial), ranking, answer
            return answer

        def apply(self, document: bytes) -> tuple[int, ...]:
            """Accept one complete document and return the k leading vocabulary IDs."""
            if type(document) is not bytes:
                raise TypeError("document must be plain bytes")
            if self._busy:
                raise RuntimeError("WordRanking is already in use")
            cache = self._cache
            if cache is not None and document == cache[0]:
                return cache[3]
            self._busy = True
            try:
                if cache is None:
                    return self._reset(document, words._counts(document))
                old, scores, ranking, answer = cache
                gaps = _plan(old, document, find_bounds, aligned)
                if gaps is None:
                    return self._reset(document, words._counts(document))
                edits = words._replace(gaps, old, document, self._lookup, scores)
                if edits:
                    # Recompute from the next complete document after any
                    # interruption that separates the two in-place changes.
                    self._cache = None
                    answer = ranking.apply(edits)
                    for i, score in edits:
                        scores[i] = score
                self._cache = document, scores, ranking, answer
                return answer
            finally:
                self._busy = False

    return WordRanking
