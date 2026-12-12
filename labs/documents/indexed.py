"""Maintain fixed-width per-scalar results under explicit UTF-8 byte edits.

Useful for category tables, classification masks and other position-independent
scalar records. Each input scalar must always contribute exactly width bytes.
"""
from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import accumulate

if __package__:
    from .chunking import split_fixed
    from .reuse import Edit, _matching_blocks
    from .splice import update as splice_snapshot
else:
    from chunking import split_fixed
    from reuse import Edit, _matching_blocks
    from splice import update as splice_snapshot


def _count(part: bytes) -> int:
    return len(part) if part.isascii() else len(part.decode("utf-8"))


def _offset(source: bytes, value: bytes, at: int, width: int) -> int:
    # The shorter side suffices. Strict decoding also rejects a split scalar.
    if at <= len(source)//2:
        return width*_count(source[:at])
    return len(value)-width*_count(source[at:])


def _evaluate(data, worker, width, maximum):
    sources = tuple(split_fixed(data, maximum))
    memo = {}
    for s in sources:
        if s not in memo:
            value = worker(s)
            if type(value) is not bytes or len(value) != width*_count(s):
                raise ValueError("worker must return exactly width bytes per Unicode scalar")
            memo[s] = value
    return sources, tuple(memo[s] for s in sources), len(memo), sum(map(len, memo))


@dataclass(frozen=True, slots=True)
class ScalarIndex:
    """Immutable revision of an indexed text. Construct with build()."""
    width: int
    maximum: int
    calls: int
    processed_bytes: int
    _worker: Callable[[bytes], bytes] = field(repr=False)
    _ends: tuple[int, ...] = field(repr=False)
    _source: tuple[bytes, ...] = field(repr=False)
    _values: tuple[bytes, ...] = field(repr=False)

    @classmethod
    def build(cls, data: bytes, worker: Callable[[bytes], bytes], *,
              width: int, maximum: int = 4096) -> ScalarIndex:
        if type(width) is not int or width <= 0:
            raise ValueError("width must be a positive integer")
        source, values, calls, size = _evaluate(data, worker, width, maximum)
        ends = tuple(accumulate(map(len, source)))
        return cls(width, maximum, calls, size, worker, ends, source, values)

    @property
    def size(self) -> int:
        return self._ends[-1] if self._ends else 0

    @property
    def pieces(self) -> int:
        return len(self._source)

    def source(self) -> bytes:
        return b"".join(self._source)

    def join(self) -> bytes:
        return b"".join(self._values)

    def replace(self, edit: Edit) -> ScalarIndex:
        """Replace one interval, retaining all other records without rerendering."""
        if not isinstance(edit, Edit):
            raise TypeError("expected an Edit")
        a, b, inserted = edit.start, edit.stop, edit.replacement
        if type(a) is not int or type(b) is not int or not 0 <= a <= b <= self.size:
            raise ValueError("invalid edit offsets")
        if type(inserted) is not bytes:
            raise TypeError("expected a UTF-8 byte replacement")
        ends = self._ends
        i, j = bisect_right(ends, a), bisect_right(ends, b)
        left = a-(ends[i-1] if i else 0)
        right = b-(ends[j-1] if j else 0)
        blocks, outputs = [], []
        if left:
            s, v = self._source[i], self._values[i]
            offset = _offset(s, v, left, self.width)
            blocks.append(s[:left])
            outputs.append(v[:offset])
        if right:
            s, v = self._source[j], self._values[j]
            offset = _offset(s, v, right, self.width)
            tail = (s[right:], v[offset:])
            j += 1
        src, vals, calls, count = _evaluate(inserted, self._worker, self.width, self.maximum)
        blocks.extend(src)
        outputs.extend(vals)
        if right:
            blocks.append(tail[0])
            outputs.append(tail[1])
        delta = len(inserted)-(b-a)
        middle_ends = tuple(accumulate(map(len, blocks), initial=a-left))[1:]
        tail_ends = ends[j:] if not delta else tuple(t+delta for t in ends[j:])
        new_ends = ends[:i]+middle_ends+tail_ends
        if (new_ends[-1] if new_ends else 0) != self.size+delta:
            raise ValueError("edit coverage mismatch")
        source = self._source[:i]+tuple(blocks)+self._source[j:]
        values = self._values[:i]+tuple(outputs)+self._values[j:]
        return ScalarIndex(self.width, self.maximum, calls, count,
                           self._worker, new_ends, source, values)

    def update(self, data: bytes, *, lookahead: int = 8) -> ScalarIndex:
        """Find matching pieces, then splice each unmatched region independently.

        No edit coordinates are required. A missed anchor merely enlarges a
        region to recompute. Changed regions are repacked to limit fragmentation.
        """
        if type(data) is not bytes:
            raise TypeError("expected a UTF-8 byte input")
        if type(lookahead) is not int or lookahead < 0:
            raise ValueError("lookahead must be a nonnegative integer")
        source, values = [], []
        old_at = new_at = count = calls = 0
        memo = dict(zip(self._source, self._values, strict=True))

        def measure(block):
            return self.width*_count(block)

        def render(changed):
            nonlocal calls, count
            out = []
            for block in split_fixed(changed, self.maximum):
                if block not in memo:
                    value = self._worker(block)
                    if type(value) is not bytes or len(value) != measure(block):
                        raise ValueError("incorrect record width")
                    memo[block] = value
                    calls += 1
                    count += len(block)
                out.append(memo[block])
            return b"".join(out)

        def gap(end, stop):
            if new_at == stop:
                return  # deleted old pieces have no output
            before = b"".join(self._source[old_at:end])
            prior = b"".join(self._values[old_at:end])
            part = data[new_at:stop]
            result = splice_snapshot(before, prior, part, render, measure)
            if len(part) <= self.maximum:
                source.append(part)
                values.append(result)
            else:
                offset = 0
                for block in split_fixed(part, self.maximum):
                    n = measure(block)
                    source.append(block)
                    values.append(result[offset:offset+n])
                    offset += n
                if offset != len(result):
                    raise ValueError("record coverage mismatch")

        matches = _matching_blocks(data, self._source, range(self.pieces),
                                   min(128, self.maximum), self.maximum*lookahead)
        for i, at, block in matches:
            gap(i, at)
            source.append(block)
            values.append(self._values[i])
            old_at, new_at = i+1, at+len(block)
        gap(self.pieces, len(data))
        ends = tuple(accumulate(map(len, source)))
        if (ends[-1] if ends else 0) != len(data):
            raise ValueError("snapshot coverage mismatch")
        return ScalarIndex(self.width, self.maximum, calls, count, self._worker,
                           ends, tuple(source), tuple(values))
