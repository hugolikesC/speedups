"""Three independent full-input controls, each with a make(vocabulary, k) interface."""

from collections import Counter
import re

from speedups.ranking import TopK

__all__ = ("direct", "package", "split", "split_from_first")
_NAMES = re.compile(rb"\b[A-Za-z_]\w*\b")
_TABLE = bytes(i if (i == 95 or 48 <= i <= 57 or 65 <= i <= 90 or 97 <= i <= 122)
               else 32 for i in range(256))


def _sort(vocabulary, k, tokens, last=None, first=None):
    ids = range(len(vocabulary))
    previous = None if first is None else tuple(map(first.__getitem__, vocabulary))
    answer = None if first is None else tuple(sorted(ids, key=previous.__getitem__, reverse=True)[:k])

    def apply(raw):
        nonlocal previous, answer, last
        if raw == last:
            return answer
        counts = Counter(tokens(raw))
        scores = tuple(map(counts.__getitem__, vocabulary))
        if scores != previous:
            answer = tuple(sorted(ids, key=scores.__getitem__, reverse=True)[:k])
            previous = scores
        last = raw
        return answer

    return apply


def direct(vocabulary, k):
    """Regular expression, Counter, stable sort."""
    return _sort(vocabulary, k, _NAMES.findall)


def _tokens(data):
    return data.translate(_TABLE).split()


def split(vocabulary, k):
    """Byte classification, built-in split, Counter, stable sort."""
    return _sort(vocabulary, k, _tokens)


def split_from_first(raw, k):
    """Same full-rescan control with a sorted first-document vocabulary."""
    first = Counter(_tokens(raw))
    names = tuple(sorted(w for w in first if not 48 <= w[0] <= 57))
    return names, _sort(names, k, _tokens, raw, first)


def package(vocabulary, k):
    """Count all names, discover changed scores and call checked TopK."""
    previous = ranking = None

    def apply(raw):
        nonlocal previous, ranking
        counts = Counter(_NAMES.findall(raw))
        scores = tuple(map(counts.__getitem__, vocabulary))
        if previous is None:
            ranking = TopK(scores, k)
            edits = ()
        else:
            edits = tuple((i, b) for i, (a, b) in enumerate(zip(previous, scores, strict=True))
                          if a != b)
        previous = scores
        return ranking.apply(edits)

    return apply
