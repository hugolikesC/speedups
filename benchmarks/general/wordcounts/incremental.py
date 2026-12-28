"""Exact top words in a fixed vocabulary, from successive complete byte strings."""

from collections import Counter
import re

from speedups.ranking import TopK

__all__ = ("make", "from_first")

# After translation, splitting on whitespace finds maximal ASCII word runs.
_TABLE = re.sub(rb"\W", b" ", bytes(range(256)))
_BREAK = re.compile(rb"\W")
_NAME = re.compile(rb"[A-Za-z_]\w*")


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
    if old is None:
        return None
    if old == new:
        return ()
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


class _Words:
    __slots__ = ("names", "lookup", "k", "previous", "scores", "ranking", "answer")

    def __init__(self, names, lookup, k):
        self.names, self.lookup, self.k = names, lookup, k
        self.previous = None

    def _reset(self, counts):
        scores = tuple(map(counts.__getitem__, self.names))
        ranking = TopK(scores, self.k)
        answer = ranking.apply(())
        self.scores = list(scores)
        self.ranking, self.answer = ranking, answer

    def __call__(self, raw):
        if type(raw) is not bytes:
            raise TypeError("each snapshot must be plain bytes")
        gaps = _plan(self.previous, raw)
        if gaps is None:
            self._reset(_counts(raw))
        elif gaps:
            edits = _replace(gaps, self.previous, raw, self.lookup, self.scores)
            if edits:
                self.answer = self.ranking.apply(edits)
                for i, score in edits:
                    self.scores[i] = score
        self.previous = raw
        return self.answer


def make(vocabulary: tuple[bytes, ...], k: int):
    """Return a stateful callable for one stream of complete byte snapshots.

    The tuple position is the ID. Each name is an ASCII word starting with
    a letter or underscore. Match maximal ASCII letter/digit/underscore
    runs case-sensitively. Rank by decreasing frequency, then increasing
    ID, including absent words. Use one caller at a time.
    """
    if type(vocabulary) is not tuple or type(k) is not int:
        raise TypeError("expected a plain tuple and a plain integer")
    if not 1 <= k <= len(vocabulary):
        raise ValueError("k must be between 1 and the vocabulary size")
    for word in vocabulary:
        if type(word) is not bytes:
            raise TypeError("names must be plain bytes")
        if not _NAME.fullmatch(word):
            raise ValueError("expected an ASCII word starting with a letter or underscore")
    lookup = {word: i for i, word in enumerate(vocabulary)}
    if len(lookup) != len(vocabulary):
        raise ValueError("duplicate name")
    return _Words(vocabulary, lookup, k)


def from_first(raw: bytes, k: int):
    """Derive the sorted vocabulary from one snapshot and seed its counts once.

    Return (vocabulary, fn). Calling fn(raw) reads the first reply.
    """
    if type(raw) is not bytes:
        raise TypeError("each snapshot must be plain bytes")
    counts = _counts(raw)
    names = tuple(sorted(w for w in counts if not 48 <= w[0] <= 57))
    engine = make(names, k)
    engine._reset(counts)
    engine.previous = raw
    return names, engine
