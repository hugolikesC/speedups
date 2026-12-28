"""Finite-state byte scans with exact reuse across snapshots and splices."""
from __future__ import annotations

from typing import NamedTuple

from .fastdiff import bounds

__all__ = ("Scan", "ScanStats")


class ScanStats(NamedTuple):
    """Cumulative successful work and the current document size and index status."""

    calls: int
    edits: int
    unchanged: int
    full_scans: int
    patches: int
    direct_bytes: int
    scanned_bytes: int
    cache_hits: int
    verified_bytes: int
    length: int
    indexed: bool


# AVL leaves normally hold 512 to 1024 bytes. A detached window can be
# smaller. When it moves, absorb a short fragment into a neighboring leaf.
_BLOCK = 1024
_MIN = 128
_ROWS = 8


class _Node:
    __slots__ = ("left", "right", "piece", "size", "height", "rows")

    def __init__(self, left, right, piece=None):
        self.left, self.right, self.piece = left, right, piece
        self.size = len(piece) if piece is not None else left.size + right.size
        self.height = 1 if piece is not None else 1 + max(left.height, right.height)
        self.rows = {}


def _balance(a, b):
    """Join two nonempty trees whose heights differ by at most two."""
    if a.height > b.height + 1:
        x, y = a.left, a.right
        if x.height >= y.height:
            return _Node(x, _Node(y, b))
        return _Node(_Node(x, y.left), _Node(y.right, b))
    if b.height > a.height + 1:
        y, z = b.left, b.right
        if z.height >= y.height:
            return _Node(_Node(a, y), z)
        return _Node(_Node(a, y.left), _Node(y.right, z))
    return _Node(a, b)


def _join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a.height > b.height + 1:
        return _balance(a.left, _join(a.right, b))
    if b.height > a.height + 1:
        return _balance(_join(a, b.left), b.right)
    return _Node(a, b)


def _build(data, a, b):
    if b - a <= _BLOCK:
        return _Node(None, None, data[a:b])
    mid = (a + b) // 2
    return _Node(_build(data, a, mid), _build(data, mid, b))


def _edge(node, last):
    if node.piece is not None:
        return None, node.piece
    if last:
        rest, piece = _edge(node.right, True)
        return _join(node.left, rest), piece
    rest, piece = _edge(node.left, False)
    return _join(rest, node.right), piece


def _seal(left, window, right):
    if not window:
        return _join(left, right)
    if len(window) < _MIN:
        if left:
            left, edge = _edge(left, True)
            window = edge + window
        else:
            right, edge = _edge(right, False)
            window += edge
    return _join(_join(left, _build(window, 0, len(window))), right)


def _cut(node, a, b):
    """Keep both untouched trees and at most one partial leaf at each edge."""
    if b == 0:
        return None, b"", b"", node
    if a == node.size:
        return node, b"", b"", None
    if a == 0 and b == node.size:
        return None, b"", b"", None
    if node.piece is not None:
        return None, node.piece[:a], node.piece[b:], None
    left, right = node.left, node.right
    m = left.size
    if b <= m:
        pre, x, y, post = _cut(left, a, b)
        return pre, x, y, _join(post, right)
    if a >= m:
        pre, x, y, post = _cut(right, a - m, b - m)
        return _join(left, pre), x, y, post
    pre, x, _, _ = _cut(left, a, m)
    _, _, y, post = _cut(right, 0, b - m)
    return pre, x, y, post


def _splice(parts, a, b, data):
    left, window, right = parts
    m = left.size if left else 0
    if m <= a and b <= m + len(window):
        x, y = window[:a - m], window[b - m:]
    else:
        left, x, y, right = _cut(_seal(*parts), a, b)
    if len(x) >= _MIN:
        left = _join(left, _build(x, 0, len(x)))
        x = b""
    if len(y) >= _MIN:
        right = _join(_build(y, 0, len(y)), right)
        y = b""
    window = b"".join((x, data, y)) if x or y else data
    if len(window) >= 2 * _MIN:
        left = _join(left, _build(window, 0, len(window)))
        window = b""
    return left, window, right


def _pieces(node, a, b):
    if node.piece is not None:
        yield node.piece[a:b]
        return
    m = node.left.size
    if a < m:
        yield from _pieces(node.left, a, min(b, m))
    if b > m:
        yield from _pieces(node.right, max(0, a - m), b - m)


def _range(parts, a, b):
    left, window, right = parts
    m = left.size if left else 0
    n = m + len(window)
    if a < m:
        yield from _pieces(left, a, min(b, m))
    if a < n and b > m:
        yield window[max(0, a - m):b - m]
    if b > n:
        yield from _pieces(right, max(0, a - n), b - n)


class _Version(NamedTuple):
    answer: tuple[int, int]
    data: bytes | None
    parts: tuple | None
    pressure: int = 0


def _flatten(parts):
    left, middle, right = parts
    size = (left.size if left else 0) + len(middle) + (right.size if right else 0)
    return b"".join(_range(parts, 0, size))


def _same(old, a, b, data):
    if b - a != len(data):
        return False
    if not data:
        return True
    if old.data is not None:
        return old.data.startswith(data, a)
    i = 0
    for chunk in _range(old.parts, a, b):
        if not data.startswith(chunk, i):
            return False
        i += len(chunk)
    return i == len(data)


def _replace(old, length, a, b, data):
    if a == 0 and b == length:
        return data
    if old.data is not None:
        src = memoryview(old.data)
        return b"".join((src[:a], data, src[b:]))
    return b"".join((*_range(old.parts, 0, a), data, *_range(old.parts, b, length)))


def _walk(table, weights, data, state):
    score = 0
    if weights is None:
        for byte in data:
            state = table[state][byte]
    else:
        for byte in data:
            score += weights[state][byte]
            state = table[state][byte]
    return state, score


class _Pass:
    """Only propagate the entry states encountered on this walk."""
    __slots__ = ("table", "weights", "scanned", "hits", "patched")

    def __init__(self, table, weights):
        self.table, self.weights = table, weights
        self.scanned = self.hits = 0
        self.patched = False

    def step(self, data, state):
        self.scanned += len(data)
        return _walk(self.table, self.weights, data, state)

    def row(self, node, state):
        rows = node.rows
        hit = rows.get(state)
        if hit is not None:
            self.hits += 1
            return hit
        if node.piece is not None:
            answer = self.step(node.piece, state)
        else:
            t, a = self.row(node.left, state)
            u, b = self.row(node.right, t)
            answer = u, a + b
        if len(rows) == _ROWS:
            del rows[next(iter(rows))]
        rows[state] = answer
        return answer

    def finish(self, parts, start):
        left, window, right = parts
        q, total = self.row(left, start) if left else (start, 0)
        if window:
            q, add = self.step(window, q)
            total += add
        if right:
            q, add = self.row(right, q)
            total += add
        return q, total


def _validate(table, weights, start, strategy, verify):
    if type(table) is not tuple:
        raise TypeError("table must be a plain tuple")
    if not 1 <= len(table) <= 256:
        raise ValueError("expected 1 to 256 states")
    for row in table:
        if type(row) is not bytes:
            raise TypeError("transition rows must be plain bytes")
        if len(row) != 256 or max(row) >= len(table):
            raise ValueError("each row needs 256 valid transitions")
    if weights is not None:
        if type(weights) is not tuple:
            raise TypeError("weights must be a plain tuple or None")
        if len(weights) != len(table):
            raise ValueError("wrong number of weight rows")
        for row in weights:
            if type(row) is not tuple or any(type(v) is not int for v in row):
                raise TypeError("weight rows must be plain tuples of plain integers")
            if len(row) != 256:
                raise ValueError("each weight row needs 256 entries")
    if type(start) is not int or type(strategy) is not str or type(verify) is not bool:
        raise TypeError("expected a plain int start, str strategy and bool verify")
    if not 0 <= start < len(table):
        raise ValueError("invalid starting state")
    if strategy not in ("auto", "direct", "indexed"):
        raise ValueError("expected auto, direct or indexed")


class Scan:
    """Scan successive byte documents or edit the latest one in place.

    table[s][b] selects the next state. If given, weights[s][b] contributes
    to an unbounded integer sum before that transition. Every answer starts
    from the same initial state and score zero. Use one caller at a time.
    """

    __slots__ = ("_table", "_weights", "_start", "_strategy", "_verify", "_busy",
                 "_current", "__weakref__")

    def __init__(self, table: tuple[bytes, ...],
                 weights: tuple[tuple[int, ...], ...] | None = None, *,
                 start: int = 0, strategy: str = "auto", verify: bool = False):
        _validate(table, weights, start, strategy, verify)
        self._table, self._weights, self._start = table, weights, start
        self._strategy, self._verify, self._busy = strategy, verify, False
        self._current = None, ScanStats(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, False)

    @property
    def stats(self) -> ScanStats:
        """Successful work so far. The direct baseline includes every document."""
        return self._current[1]

    def clear(self) -> None:
        """Forget the current version and adaptation. Retain cumulative counters."""
        if self._busy:
            raise RuntimeError("Scan already in use")
        self._busy = True
        try:
            self._current = None, self.stats._replace(length=0, indexed=False)
        finally:
            self._busy = False

    def apply(self, document: bytes) -> tuple[int, int]:
        """Supply one complete immutable snapshot."""
        if type(document) is not bytes:
            raise TypeError("document must be plain bytes")
        return self._update(document, 0, 0, None)

    def edit(self, begin: int, end: int, replacement: bytes) -> tuple[int, int]:
        """Replace [begin, end) in the latest successful document."""
        if type(begin) is not int or type(end) is not int or type(replacement) is not bytes:
            raise TypeError("edit requires two plain integer offsets and plain bytes")
        if self._current[0] is None:
            raise RuntimeError("apply an initial document before editing")
        if not 0 <= begin <= end <= self.stats.length:
            raise ValueError("invalid byte interval")
        return self._update(None, begin, end, replacement)

    def _update(self, raw, a, b, data):
        if self._busy:
            raise RuntimeError("Scan already in use")
        self._busy = True
        try:
            old, s = self._current
            editing = raw is None
            n = s.length - (b - a) + len(data) if editing else len(raw)
            work = _Pass(self._table, self._weights)
            new = self._advance(old, s.length, n, raw, a, b, data, work)
            if self._verify:
                doc = raw
                if editing:
                    prior = old.data if old.data is not None else _flatten(old.parts)
                    doc = prior[:a] + data + prior[b:]
                if new.parts is not None and _flatten(new.parts) != doc:
                    raise AssertionError("incorrect indexed bytes")
                if new.answer != _walk(self._table, self._weights, doc, self._start):
                    raise AssertionError("indexed result differs from complete scan")
            same = new is old
            if same and not editing and old.data is None:
                new = old._replace(data=raw)
            counters = ScanStats(
                s.calls + 1, s.edits + editing, s.unchanged + same,
                s.full_scans + (not same and not work.patched), s.patches + work.patched,
                s.direct_bytes + n, s.scanned_bytes + work.scanned,
                s.cache_hits + work.hits, s.verified_bytes + (n if self._verify else 0),
                n, new.parts is not None,
            )
            self._current = new, counters
            return new.answer
        finally:
            self._busy = False

    def _advance(self, old, length, n, raw, a, b, data, work):
        mode, start = self._strategy, self._start
        threshold = 2048 if self._weights is not None else 4096
        indexed = mode == "indexed" or (mode == "auto" and n >= threshold)
        pressure = 0
        if mode != "direct" and old is not None:
            if raw is None:
                if _same(old, a, b, data):
                    return old
            else:
                prior = old.data if old.data is not None else _flatten(old.parts)
                if raw == prior:
                    return old

            if mode == "auto" and old.pressure < 0:
                indexed, pressure = False, old.pressure + 1
            elif indexed and length:
                if raw is not None:
                    a, b, p, q = bounds(prior, raw)
                kept = length - (b - a)
                if mode == "auto" and 2 * kept < n and a != length:
                    indexed = False
                elif old.parts is not None:
                    if raw is not None:
                        data = raw[p:q]
                    parts = _splice(old.parts, a, b, data)
                    work.patched = True
                    answer = self._patch(work, old, parts, length, a, b, data)
                    # Four expensive patches buy three direct scans before
                    # trying the index again. Neither decision affects answers.
                    if mode == "auto" and 4 * work.scanned >= 3 * n:
                        pressure = -3 if old.pressure >= 3 else old.pressure + 1
                    return _Version(answer, raw, parts, pressure)
        if raw is None:
            raw = _replace(old, length, a, b, data)
        if indexed:
            parts = (_build(raw, 0, n), b"", None) if n >= _MIN else (None, raw, None)
            return _Version(work.finish(parts, start), raw, parts)
        return _Version(work.step(raw, start), raw, None, pressure)

    def _patch(self, work, old, parts, length, a, b, data):
        state, score = old.answer
        if a == length:
            # Appending needs only the previous result and the extra bytes.
            work.hits += 1
            state, extra = work.step(data, state)
            answer = state, score + extra
            root, window, _ = parts
            if root and not root.rows:
                if not window:
                    root.rows[self._start] = answer
                elif root.size == length:
                    root.rows[self._start] = old.answer
            return answer
        if len(self._table) == 1 and b - a <= length - (b - a):
            # In a single state every byte contributes independently.
            work.hits += 1
            if self._weights is None:
                return old.answer
            removed = (old.data[a:b] if old.data is not None
                       else b"".join(_range(old.parts, a, b)))
            return 0, score - work.step(removed, 0)[1] + work.step(data, 0)[1]
        return work.finish(parts, self._start)
