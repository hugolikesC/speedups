"""Exact comparisons of titles, tag lists and other text records.

TextScorer(keys) compiles one reference string or a nonempty collection of
acceptable strings for each row. Reuse it for streams of aligned records.

>>> labels = TextScorer([["Blue Lake", "Lake Blue"], "oak oak elm"])
>>> labels.evaluate(["  BLUE lake ", "elm oak"])
{'exact_match': '0.500000', 'f1': '0.900000'}

Normalization uses Python's Unicode tables. Apply NFC, str.casefold(), NFC
again, then split on Unicode whitespace and join with single ASCII spaces.
All words, punctuation, accents, numbers and symbols are retained. For
cross-host reproducibility, use the same Unicode database version.

Exact match requires identical normalized tokens in order. Multiset F1 is
twice the sum of the smaller count of each token divided by the combined
token count. Two empty texts match perfectly. One empty text scores zero
against nonempty text. Both scores take the best value over the references,
so duplicating a reference or changing reference order has no effect.

All item scores and means are fractions. Only evaluate() rounds, once per
mean, on the unit interval using nearest with ties to even. No floats are
used. Python 3.10 or later, standard library only.
"""

from __future__ import annotations

from collections import Counter, deque, namedtuple
from collections.abc import Iterable, Iterator
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from operator import getitem
from threading import RLock
from weakref import proxy
from unicodedata import normalize as _unicode_normalize

__all__ = ["TextScorer", "normalize", "score_answer"]

References = str | Iterable[str]
Score = tuple[Fraction, Fraction]
_ZERO = Fraction(0)
_ONE = Fraction(1)
_MISS = (_ZERO, _ZERO)
_MATCH = (_ONE, _ONE)
_REORDERED = (_ZERO, _ONE)
_INDEX_AT = 12

# Validate before any cache lookup. The built-in descriptor returns an
# ordinary string with the same contents, including for subclasses with
# custom equality, hashing or display. It rejects non-string arguments.
_plain = str.__str__


def _tokens(text: str) -> tuple[str, ...]:
    text = _plain(text)
    if text.isascii():
        return tuple(text.casefold().split())
    folded = _unicode_normalize("NFC", text).casefold()
    return tuple(_unicode_normalize("NFC", folded).split())


def normalize(text: str) -> str:
    """Return the canonical string used for exact comparisons."""
    return " ".join(_tokens(text))


class _Text:
    __slots__ = ("tokens", "counts")

    def __init__(self, tokens: tuple[str, ...]):
        self.tokens = tokens
        self.counts = {tokens[0]: 1} if len(tokens) == 1 else Counter(tokens)


class _Group:
    """Share one search index among equivalent sets of reference texts."""

    __slots__ = ("exact", "references", "postings")

    def __init__(self, refs: tuple[_Text, ...]):
        self.exact = frozenset(ref.tokens for ref in refs)
        self.references = refs
        self.postings = None
        if len(refs) >= _INDEX_AT:
            index: dict[str, list[tuple[_Text, int]]] = {}
            for ref in refs:
                for word, count in ref.counts.items():
                    index.setdefault(word, []).append((ref, count))
            self.postings = index


_Key = _Text | _Group


def _compile(keys: Iterable[References], cache_size: int) -> tuple[_Key, ...]:
    # Canonical objects are shared by all rows. Raw spellings and container
    # order are temporary construction aids and can be released afterwards.
    texts: dict[tuple[str, ...], _Text] = {}
    groups: dict[frozenset[_Text], _Group] = {}

    @lru_cache(maxsize=cache_size)
    def reference(raw: str) -> _Text:
        tokens = _tokens(raw)
        ref = texts.get(tokens)
        if ref is None:
            texts[tokens] = ref = _Text(tokens)
        return ref

    @lru_cache(maxsize=cache_size)
    def group(raw: tuple[str, ...]) -> _Key:
        if not raw:
            raise ValueError("each key must have at least one reference")
        refs = tuple(dict.fromkeys(reference(s) for s in raw))
        if len(refs) == 1:
            return refs[0]
        key = frozenset(refs)
        result = groups.get(key)
        if result is None:
            groups[key] = result = _Group(refs)
        return result

    if isinstance(keys, (str, bytes)):
        raise TypeError("keys must contain one reference or reference group per row")
    return tuple(reference(_plain(k)) if isinstance(k, str)
                 else group(tuple(map(_plain, k))) for k in keys)


def _overlap(left: dict[str, int], right: dict[str, int]) -> int:
    if len(left) > len(right):
        left, right = right, left
    total = 0
    lookup = right.get
    for word, count in left.items():
        other = lookup(word, 0)
        total += count if count < other else other
    return total


def _partial(shared: int, total: int) -> Score:
    if not shared:
        return _MISS
    if 2 * shared == total:
        return _REORDERED
    return _ZERO, Fraction(2 * shared, total)


def _compare(key: _Key, value: _Text) -> Score:
    tokens = value.tokens
    n = len(tokens)
    if isinstance(key, _Text):
        if key.tokens == tokens:
            return _MATCH
        return _partial(_overlap(value.counts, key.counts), n + len(key.tokens))

    if tokens in key.exact:
        return _MATCH
    if not tokens:
        return _MISS

    # Compare ratios by cross products. Only construct a fraction for
    # the winning reference. The factor of two is common to every score.
    best, denom = 0, 1
    if key.postings is None:
        for ref in key.references:
            m = len(ref.tokens)
            total = n + m
            if best and (n if n < m else m) * denom <= best * total:
                continue
            shared = _overlap(value.counts, ref.counts)
            if shared * denom > best * total:
                if 2 * shared == total:
                    return _REORDERED
                best, denom = shared, total
    else:
        # References with no shared token cannot improve on zero.
        shared_counts: dict[_Text, int] = {}
        for word, count in value.counts.items():
            for ref, other in key.postings.get(word, ()):
                common = count if count < other else other
                shared_counts[ref] = shared_counts.get(ref, 0) + common
        for ref, shared in shared_counts.items():
            total = n + len(ref.tokens)
            if shared * denom > best * total:
                if 2 * shared == total:
                    return _REORDERED
                best, denom = shared, total
    return _partial(best, denom)


def score_answer(answer: str, references: References) -> Score:
    """Compare a single record with one or more acceptable strings."""
    if isinstance(references, str):
        key = _Text(_tokens(references))
    else:
        refs = tuple(_Text(tokens) for tokens in dict.fromkeys(map(_tokens, references)))
        if not refs:
            raise ValueError("each key must have at least one reference")
        key = refs[0] if len(refs) == 1 else _Group(refs)
    return _compare(key, _Text(_tokens(answer)))


def _fixed(value: Fraction, places: int) -> str:
    # Round by integer remainder, independent of the ambient decimal context.
    q, r = divmod(value.numerator * 10**places, value.denominator)
    if 2 * r > value.denominator or (2 * r == value.denominator and q % 2):
        q += 1
    if not places:
        return str(q)
    # Decimal(int) is exact even for output beyond the int-to-string limit.
    digits = format(Decimal(q), "f").zfill(places + 1)
    return digits[:-places] + "." + digits[-places:]


_CacheInfo = namedtuple("CacheInfo", "hits misses maxsize currsize")


class _Lookup(dict):
    """The compiled key identifies the table, so hits hash only one string."""

    __slots__ = ("key", "owner")

    def __init__(self, key, owner):
        self.key = key
        self.owner = owner

    def __missing__(self, text):
        return self.owner._insert(self, text)


def _tables(keys, owner, capacity):
    # Limit the number of dictionaries as well as the total entries.
    # A single shared LRU is more compact for high-cardinality keys.
    if not capacity or not keys:
        return None
    tables = {}
    for key in keys:
        tables[key] = None
        if len(tables) > capacity:
            return None
    # Avoid a reference cycle through the eviction queue and these tables.
    weak_owner = proxy(owner)
    for key in tables:
        tables[key] = _Lookup(key, weak_owner)
    return tuple(map(tables.__getitem__, keys))


class TextScorer:
    """Compile aligned reference keys once for repeated comparisons.

    Each row can be a string or an iterable of alternate strings. Use ""
    to designate an empty reference. An empty reference collection is
    invalid. Row indices start at zero and must be nonnegative.

    Two per-instance caches each retain at most cache_size entries.
    Parsed strings use LRU eviction. For up to cache_size distinct compiled
    keys, score tables share a single FIFO budget across all keys. This
    avoids hashing the key again or maintaining a recency list on hits.
    Larger catalogs use one LRU of (compiled key, text) pairs instead.
    The bound counts entries, not bytes. Zero disables both caches.
    The compiled keys and reference indexes live for the scorer's lifetime.
    Input strings that miss the caches are never added to the reference
    indexes. Construction uses temporary maps for reference deduplication.
    """

    def __init__(self, keys: Iterable[References], *, cache_size: int = 4096):
        if type(cache_size) is not int:
            raise TypeError("cache_size must be an integer")
        if cache_size < 0:
            raise ValueError("cache_size must be nonnegative")
        self._keys = _compile(keys, cache_size)

        @lru_cache(maxsize=cache_size)
        def parsed(text: str) -> _Text:
            return _Text(_tokens(text))

        @lru_cache(maxsize=cache_size)
        def compare(key: _Key, text: str) -> Score:
            return _compare(key, parsed(text))

        self._parsed = parsed
        self._compare = compare
        self._queue = None
        rows = _tables(self._keys, self, cache_size)
        if rows is not None:
            self._keys = rows
            self._compare = getitem
            self._queue = deque()
            self._capacity = cache_size
            self._calls = self._misses = 0
            self._lock = RLock()

    def _insert(self, table, text):
        value = _compare(table.key, self._parsed(text))
        with self._lock:
            self._misses += 1
            if text in table:  # A concurrent miss may have filled it.
                return table[text]
            if len(self._queue) == self._capacity:
                previous, raw = self._queue.popleft()
                del previous[raw]
                if not previous:
                    previous.clear()  # Release storage for an inactive key.
            table[text] = value
            self._queue.append((table, text))
        return value

    def __len__(self) -> int:
        return len(self._keys)

    def score(self, index: int, answer: str) -> Score:
        """Return exact match and multiset F1 for one indexed text."""
        if type(index) is not int:
            raise TypeError("index must be an integer")
        if index < 0:
            raise IndexError("negative row index")
        result = self._compare(self._keys[index], _plain(answer))
        if self._queue is not None:
            self._calls += 1
        return result

    def iter_scores(self, answers: Iterable[str]) -> Iterator[Score]:
        """Stream ordered score pairs. Exhaust the stream to verify its length."""
        if isinstance(answers, (str, bytes)):
            raise TypeError("answers must contain one string per row")
        compare = self._compare
        for key, text in zip(self._keys, answers, strict=True):
            value = compare(key, _plain(text))
            if self._queue is not None:
                self._calls += 1
            yield value

    def score_many(self, answers: Iterable[str]) -> list[Score]:
        """Return exact score pairs in input order, requiring one text per row."""
        if type(answers) not in (list, tuple):
            return list(self.iter_scores(answers))
        if len(answers) != len(self._keys):
            raise ValueError("expected one string per row")
        # Exact built-ins have known lengths, so a C-level map is safe.
        # For arbitrary iterables the strict zip in iter_scores checks both ends.
        results = []
        try:
            results.extend(map(self._compare, self._keys, map(_plain, answers)))
        finally:
            if self._queue is not None:
                self._calls += len(results)
        if len(results) != len(self._keys) or len(answers) != len(self._keys):
            raise ValueError("record count changed during comparison")
        return results

    def mean(self, answers: Iterable[str]) -> Score:
        """Compute exact arithmetic means without retaining individual results."""
        hits = 0
        parts: dict[int, int] = {}
        for exact, f1 in self.iter_scores(answers):
            hits += exact.numerator
            if f1:
                d = f1.denominator
                parts[d] = parts.get(d, 0) + f1.numerator
        if not self._keys:
            raise ValueError("cannot average zero rows")
        total = sum((Fraction(n, d) for d, n in parts.items()), _ZERO)
        return Fraction(hits, len(self)), total / len(self)

    def evaluate(self, answers: Iterable[str], *, places: int = 6) -> dict[str, str]:
        """Format mean scores on [0, 1] with round-half-even at the requested scale."""
        if type(places) is not int:
            raise TypeError("places must be an integer")
        if places < 0:
            raise ValueError("places must be nonnegative")
        exact, f1 = self.mean(answers)
        return {"exact_match": _fixed(exact, places), "f1": _fixed(f1, places)}

    def cache_info(self) -> dict:
        """Return independent cache statistics for parsed strings and scores."""
        if self._queue is None:
            pairs = self._compare.cache_info()
        else:
            pairs = _CacheInfo(self._calls - self._misses, self._misses,
                               self._capacity, len(self._queue))
        return {"strings": self._parsed.cache_info(), "pairs": pairs}

    def clear_cache(self) -> None:
        """Drop remembered input strings and scores while keeping compiled keys."""
        self._parsed.cache_clear()
        if self._queue is None:
            self._compare.cache_clear()
            return
        with self._lock:
            for table, _ in self._queue:
                table.clear()
            self._queue.clear()
            self._calls = self._misses = 0
