"""Search complete documents with a trusted pattern and bounded result reuse."""
from __future__ import annotations

from collections import OrderedDict
import re
from typing import NamedTuple

__all__ = ("compile_auto", "Search", "Hit", "SearchStats")

# Conservative literal promotion from benchmarks/guarded/auto/literal_first.py.
_ALLOWED = int(re.ASCII | re.UNICODE | re.DOTALL | re.MULTILINE)
_ASSERT = ("(?=", "(?!", "(?<=", "(?<!")
_KNOWN = (*_ASSERT, "(?:", "(?P<", "(?P=", "(?>", "(?(")


def _group_end(s, i):
    """Return the end of an assertion, declining uncertain lexical syntax."""
    depth = 0
    while i < len(s):
        c = s[i]
        i += 1
        if c == "\\":
            if s.startswith("N", i):
                return None
            i += 1
        elif c == "[":
            i += s.startswith("^", i)
            i += s.startswith("]", i)
            while i < len(s) and s[i] != "]":
                if s[i] == "[" or s.startswith("\\N", i):
                    return None
                i += 2 if s[i] == "\\" else 1
            i += 1
        elif c == "(":
            # In particular, no comments or scope changes inside the prefix.
            if s.startswith("?", i) and not s.startswith(_KNOWN, i-1):
                return None
            depth += 1
        elif c == ")":
            depth -= 1
            if not depth:
                return i
    return None


def _assertion_run(s):
    i = 0
    while i < len(s):
        if s.startswith(_ASSERT, i):
            i = _group_end(s, i)
            if i is None:
                return 0
        elif s.startswith((r"\b", r"\B", r"\A", r"\Z", r"\z"), i):
            i += 2
        elif s[i] in "^$":
            i += 1
        else:
            break
    return i


def _literal_run(s, start):
    i = start
    # Bound the extra literal copy. Leave a quantified atom in the suffix.
    for _ in range(32):
        if i == len(s) or s[i] in ".^$*+?{}[]|()":
            break
        j = i+1
        if s[i] == "\\":
            code = s[j]
            if code in "xuU":
                j += {"x": 3, "u": 5, "U": 9}[code]
            elif code in "afnrtv" or (code.isascii() and not code.isalnum()):
                j += 1
            else:
                break
        if j < len(s) and s[j] in "*+?{":
            break
        # A skipped regex comment can conceal an attached quantifier.
        if s.startswith("(?", j) and not s.startswith(_KNOWN, j):
            break
        i = j
    return i


def compile_auto(source, flags=0) -> re.Pattern:
    """Try A M S -> M (?<= A M ) S for leading zero-width assertions A.

    Accept the same arguments as re.compile and return a native pattern.
    The original compile validates syntax. Unsupported shapes retain that
    pattern unchanged. A successful promotion changes .pattern.
    """
    return _promote(re.compile(source, flags))


def _promote(original):
    raw = original.pattern
    if type(raw) not in (str, bytes) or original.flags & ~_ALLOWED:
        return original
    s = raw.decode("latin-1") if type(raw) is bytes else raw
    if s.startswith(r"\A") or (s.startswith("^") and not original.flags & re.MULTILINE):
        return original  # Preserve a direct start-of-string search.
    i = _assertion_run(s)
    if not i:
        return original
    j = _literal_run(s, i)
    if j == i:
        return original

    # s[:j] is exactly A M. The second copy of M has no captures and
    # puts the original assertions back at the start of the first M.
    candidate = s[i:j] + "(?<=" + s[:j] + ")" + s[j:]
    if type(raw) is bytes:
        candidate = candidate.encode("latin-1")
    try:
        result = re.compile(candidate, original.flags)
    except (re.error, OverflowError, RecursionError, Warning):
        # A backreference legal outside a lookbehind can be illegal inside it.
        return original
    if (result.flags, result.groups, result.groupindex) != (
            original.flags, original.groups, original.groupindex):
        return original
    return result


class Hit(NamedTuple):
    """Immutable match data. Group zero is the entire match."""

    spans: tuple[tuple[int, int], ...]
    values: tuple[str | bytes | None, ...]
    names: tuple[tuple[str, int], ...]
    lastindex: int | None
    lastgroup: str | None


class SearchStats(NamedTuple):
    """Document counts since clear and the current number of resident entries."""

    requests: int
    hits: int
    misses: int
    size: int
    capacity: int


def _scan(pattern, names, document):
    return tuple(Hit(m.regs, (m[0],) + m.groups(), names, m.lastindex, m.lastgroup)
                 for m in pattern.finditer(document))


def _agrees(original, document, hits):
    """Independently inspect numbered groups in a fresh ordinary search."""
    groups = range(original.groups + 1)
    names = tuple(original.groupindex.items())
    count = 0
    for m in original.finditer(document):
        if count >= len(hits):
            return False
        expected = (tuple(m.span(i) for i in groups), tuple(m[i] for i in groups),
                    names, m.lastindex, m.lastgroup)
        if hits[count] != expected:
            return False
        count += 1
    return count == len(hits)


class Search:
    """Find every nonoverlapping match in a tuple of plain str or bytes documents.

    Auto and its reuse alias promote eligible literals and keep a bounded LRU.
    Direct uses the original expression and always scans each input. A zero
    capacity disables storage. Verification also rescans repeated documents
    with the original expression. Use one caller per instance at a time.
    """

    __slots__ = ("_original", "_pattern", "_names", "_cache", "_capacity",
                 "_stats", "_verify", "_busy")

    def __init__(self, source, flags=0, *, strategy="auto", verify=False, capacity=128):
        if type(strategy) is not str:
            raise TypeError("strategy must be a plain string")
        if strategy not in ("auto", "direct", "reuse"):
            raise ValueError("unknown search strategy")
        if type(verify) is not bool:
            raise TypeError("verify must be a boolean")
        if type(capacity) is not int:
            raise TypeError("capacity must be a plain integer")
        if capacity < 0:
            raise ValueError("capacity must be nonnegative")
        if type(source) not in (str, bytes, re.Pattern):
            raise TypeError("expected a plain str, bytes or compiled regular expression")
        original = re.compile(source, flags)
        raw = original.pattern
        if type(raw) not in (str, bytes):
            raise TypeError("expected a plain str or bytes pattern")
        self._original = original
        self._pattern = original if strategy == "direct" else _promote(original)
        self._names = tuple(self._pattern.groupindex.items())
        # Byte character categories can depend on the locale at match time.
        # Scoped (?L:...) may be present even when the global flags omit L.
        locale = type(raw) is bytes and (original.flags & re.LOCALE or
                                        re.search(rb"\(\?[a-zA-Z]*L", raw))
        self._cache = OrderedDict() if capacity and strategy != "direct" and not locale else None
        self._capacity = capacity
        self._verify = verify
        self._busy = False
        self.clear()

    @property
    def stats(self) -> SearchStats:
        """Return an immutable snapshot. A request is one document."""
        return self._stats

    def clear(self) -> None:
        """Discard saved documents, matches and counts. Keep the compiled pattern."""
        if self._busy:
            raise RuntimeError("Search is already in use")
        if self._cache is not None:
            self._cache.clear()
        self._stats = SearchStats(0, 0, 0, 0, self._capacity)

    def apply(self, documents: tuple[str, ...] | tuple[bytes, ...]) -> tuple[tuple[Hit, ...], ...]:
        """Return one ordered tuple of immutable hits for each document."""
        if self._busy:
            raise RuntimeError("Search is already in use")
        kind = type(self._original.pattern)
        if type(documents) is not tuple or any(type(doc) is not kind for doc in documents):
            raise TypeError("expected a plain tuple of documents matching the pattern type")
        self._busy = True
        try:
            return self._apply(documents)
        finally:
            self._busy = False

    def _apply(self, documents):
        cache = self._cache
        prev = self._stats
        hits = prev.hits
        replies = []
        try:
            for i, doc in enumerate(documents):
                row = cache.get(doc) if cache is not None else None
                if row is None:
                    row = _scan(self._pattern, self._names, doc)
                    if cache is not None:
                        cache[doc] = row
                        if len(cache) > self._capacity:
                            cache.popitem(last=False)
                else:
                    cache.move_to_end(doc)
                    hits += 1
                if self._verify and not _agrees(self._original, doc, row):
                    raise AssertionError(f"search verification failed at document {i}")
                replies.append(row)
            result = tuple(replies)
            requests = prev.requests + len(documents)
            size = len(cache) if cache is not None else 0
            self._stats = SearchStats(requests, hits, requests - hits, size, self._capacity)
            return result
        except BaseException:
            # Never serve a partial batch or a failed verification from the cache.
            if cache is not None:
                cache.clear()
            self._stats = prev._replace(size=0)
            raise
