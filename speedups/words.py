"""Rank a fixed vocabulary on successive complete byte documents."""
from __future__ import annotations

from collections import Counter
import re

from .ranking import TopK

__all__ = ("WordRanking",)

# Byte patterns use ASCII word characters. Translation leaves only that
# alphabet plus spaces, so split() never cuts a valid token in half.
_BREAK = re.compile(rb"\W")
_TABLE = _BREAK.sub(b" ", bytes(range(256)))
_NAME = re.compile(rb"[A-Za-z_]\w*")


# Adapted from benchmarks/general/wordcounts/incremental.py.
def _start(raw, first, end):
    """Back off to a cut just after a separator or to a known-safe endpoint."""
    if first == end or _TABLE[raw[end - 1]] == 32:
        return end
    width = 16
    while end > first:
        lo = max(first, end - width)
        match = _BREAK.search(raw, lo, end)
        if match:
            return match.end()
        end = lo
        width *= 2
    return first


def _visit(old, view, new, gaps, a, b, p, q, depth):
    # Peel equal power-of-two blocks from both ends. Their positions can
    # differ between documents. The two ends never overlap on either side.
    first, last = a, b
    span = min(b - a, q - p)
    if span >= 32:
        step = 1 << (span.bit_length() - 1)
        while step >= 32:
            if step <= span and new.startswith(view[a:a+step], p):
                a += step
                p += step
                span -= step
            if step <= span and new.endswith(view[b-step:b], p, q):
                b -= step
                q -= step
                span -= step
            step >>= 1
    if a == b and p == q:
        return

    # Move both cuts into the equal bytes until no word crosses a seam.
    left = _start(old, first, a)
    p -= a - left
    a = left
    if b < last:
        match = _BREAK.search(old, b, last)
        right = match.end() if match else last
        q += right - b
        b = right

    # Multiple dispersed edits can leave a large unchanged middle.
    # A shared separator supplies a safe partition even on repeated text.
    if depth < 2 and min(b - a, q - p) >= 1536:
        for center in ((a+b)//2, (3*a+b)//4):
            cut = _BREAK.search(old, center - 48, center + 48)
            if cut:
                at = new.find(view[center-96:center+96], p, q)
                if at >= 0:
                    i = cut.end()
                    j = at + 96 + i - center
                    _visit(old, view, new, gaps, a, i, p, j, depth + 1)
                    _visit(old, view, new, gaps, i, b, j, q, depth + 1)
                    return
    gaps.append((a, b, p, q))


def _gaps(old, new):
    """Pairs of old and new intervals left after skipping exact whole-word regions."""
    view = memoryview(old)
    gaps = []
    _visit(old, view, new, gaps, 0, len(old), 0, len(new), 0)
    return gaps


def _plan(old, new):
    """None requests a clean recount. Otherwise return the gaps to subtract and add."""
    if min(len(old), len(new)) < 128:
        return None
    gaps = _gaps(old, new)
    cost = sum(b - a + q - p for a, b, p, q in gaps)
    return gaps if 2 * cost <= len(new) else None


def _counts(raw):
    return Counter(raw.translate(_TABLE).split())


def _replace(gaps, old, new, lookup, scores):
    if len(gaps) == 1:
        a, b, p, q = gaps[0]
        removed, added = _counts(old[a:b]), _counts(new[p:q])
    else:
        # A separator is necessary between distinct gaps.
        removed = _counts(b" ".join(old[a:b] for a, b, _, _ in gaps))
        added = _counts(b" ".join(new[p:q] for _, _, p, q in gaps))
    edits = []
    for word, count in added.items():
        delta = count - removed.pop(word, 0)
        if delta:
            i = lookup.get(word)
            if i is not None:
                edits.append((i, scores[i] + delta))
    for word, count in removed.items():
        i = lookup.get(word)
        if i is not None:
            edits.append((i, scores[i] - count))
    return tuple(edits)


def _check_k(k):
    if type(k) is not int:
        raise TypeError("k must be a plain integer")
    if k < 1:
        raise ValueError("k must be positive")


class WordRanking:
    """Track the k most frequent vocabulary IDs across complete byte documents.

    Supply a plain tuple of distinct ASCII byte names. The first character
    must be a letter or underscore. Later characters may also be digits.
    Each position is a zero-based ID. Smaller IDs win ties, even at zero.
    Use a plain integer k from 1 through the vocabulary size.

    Each instance handles one stream, one caller at a time. Revisions may
    change arbitrarily. No edit positions or change descriptions are needed.
    """

    __slots__ = ("_vocabulary", "_lookup", "_k", "_cache", "_busy")

    def __init__(self, vocabulary: tuple[bytes, ...], k: int) -> None:
        if type(vocabulary) is not tuple:
            raise TypeError("vocabulary must be a plain tuple")
        _check_k(k)
        if k > len(vocabulary):
            raise ValueError("k exceeds the vocabulary size")
        for word in vocabulary:
            if type(word) is not bytes:
                raise TypeError("vocabulary entries must be plain bytes")
            if not _NAME.fullmatch(word):
                raise ValueError("expected an ASCII word starting with a letter or underscore")
        lookup = {word: i for i, word in enumerate(vocabulary)}
        if len(lookup) != len(vocabulary):
            raise ValueError("duplicate vocabulary entry")
        self._vocabulary = vocabulary
        self._lookup = lookup
        self._k = k
        self._cache = None
        self._busy = False

    @classmethod
    def from_first(cls, raw: bytes, k: int) -> WordRanking:
        """Seed a fixed, byte-sorted vocabulary and counts from the first document.

        At least k distinct valid words must occur in raw. Calling apply(raw)
        retrieves the seeded reply. Later documents cannot introduce new IDs.
        """
        if type(raw) is not bytes:
            raise TypeError("raw must be plain bytes")
        _check_k(k)
        counts = _counts(raw)
        # Translation preserves exactly ASCII word characters. Exclude every
        # run beginning with a digit, including any letters later in that run.
        names = tuple(sorted(w for w in counts if not 48 <= w[0] <= 57))
        instance = cls(names, k)
        instance._reset(raw, counts)
        return instance

    @property
    def vocabulary(self) -> tuple[bytes, ...]:
        """Read-only tuple mapping each ID to its byte name."""
        return self._vocabulary

    def clear(self) -> None:
        """Release the saved document, counts and ranking. Keep the vocabulary and k."""
        if self._busy:
            raise RuntimeError("WordRanking is already in use")
        self._cache = None

    def _reset(self, document, counts):
        initial = tuple(map(counts.__getitem__, self._vocabulary))
        ranking = TopK(initial, self._k)
        answer = ranking.apply(())
        self._cache = document, list(initial), ranking, answer
        return answer

    def apply(self, document: bytes) -> tuple[int, ...]:
        """Return k IDs by decreasing count, then increasing ID, as an immutable tuple.

        Match maximal ASCII letter, digit and underscore runs case-sensitively.
        A leading digit disqualifies the entire run. Every other byte is a
        separator. Both an empty document and a complete rewrite are valid.
        """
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
                return self._reset(document, _counts(document))

            old, scores, ranking, answer = cache
            gaps = _plan(old, document)
            if gaps is None:
                return self._reset(document, _counts(document))

            edits = _replace(gaps, old, document, self._lookup, scores)
            if edits:
                # TopK and our frequency list change in place. Detach both
                # first so an interruption can only force a clean recount.
                self._cache = None
                answer = ranking.apply(edits)
                for i, score in edits:
                    scores[i] = score
            self._cache = document, scores, ranking, answer
            return answer
        finally:
            self._busy = False
