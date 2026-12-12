"""Search, index and checksum documents stored as a shared prefix plus tails.

All comparisons are literal. Text positions count Python characters, binary
positions count bytes. No normalization or case folding is performed.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
from hashlib import sha256
from typing import Generic, Iterable, Iterator, TypeVar


_Row = TypeVar("_Row", str, bytes)


def _type(value, expected):
    if type(value) is not expected:
        raise TypeError("use either builtin str throughout or builtin bytes throughout")


def _next_prefix(value: _Row) -> _Row | None:
    """Smallest value greater than every extension, or None if unbounded."""
    binary = type(value) is bytes
    maximum = 255 if binary else 0x10FFFF
    for i in range(len(value) - 1, -1, -1):
        unit = value[i] if binary else ord(value[i])
        if unit < maximum:
            return value[:i] + (bytes([unit + 1]) if binary else chr(unit + 1))
    return None


@dataclass(frozen=True, slots=True, init=False, repr=False)
class PrefixBatch(Generic[_Row]):
    """Immutable documents of the form prefix + tails[i]."""

    prefix: _Row
    tails: tuple[_Row, ...]

    def __init__(self, prefix: _Row, tails: Iterable[_Row]):
        kind = type(prefix)
        if kind is not str and kind is not bytes:
            raise TypeError("prefix must be str or bytes")
        if isinstance(tails, (str, bytes, bytearray)):
            raise TypeError("pass a collection of tails")
        frozen = tuple(tails)
        for tail in frozen:
            _type(tail, kind)
        object.__setattr__(self, "prefix", prefix)
        object.__setattr__(self, "tails", frozen)

    def __len__(self) -> int:
        return len(self.tails)

    @property
    def stored_units(self) -> int:
        """Logical payload in bytes or code points, excluding object overhead."""
        return len(self.prefix) + sum(map(len, self.tails))

    @property
    def total_units(self) -> int:
        """Total length of all complete documents."""
        return len(self.prefix) * len(self.tails) + sum(map(len, self.tails))

    def __iter__(self) -> Iterator[_Row]:
        for tail in self.tails:
            yield self.prefix + tail

    def chunks(self, i: int) -> tuple[_Row, _Row]:
        return self.prefix, self.tails[i]

    def find(self, needle: _Row) -> list[int]:
        """Exact first position in each document, in original order.

        The common region is searched once. A crossing match can only use
        the last m-1 units of the prefix and the first m-1 of each tail.
        """
        head = self.prefix
        _type(needle, type(head))
        if not self.tails:
            return []
        pos = head.find(needle)
        if pos >= 0:
            return [pos] * len(self.tails)

        offset = len(head)
        width = len(needle) - 1
        if not head:
            return [tail.find(needle) for tail in self.tails]

        result = []
        add = result.append
        # The last prefix unit must occur before the last unit of a
        # crossing match. A failed test permits a pure tail search.
        edge_length = needle.rfind(head[-1:], 0, min(width, offset)) + 1
        if edge_length and width >= 4095 and len(self.tails) >= 16:
            # Compile candidate overlaps once when a per-row bridge would
            # repeatedly copy a large portion of the same pattern.
            if __package__:
                from .crossings import search
            else:
                from crossings import search
            return search(head, self.tails, needle)
        if edge_length and needle.rfind(head[-1:], 0, edge_length - 1) < 0:
            # Only one possible alignment. Check its left part just once.
            if head.endswith(needle[:edge_length]):
                right = needle[edge_length:]
                start = offset - edge_length
                for tail in self.tails:
                    if tail.startswith(right):
                        add(start)
                    else:
                        hit = tail.find(needle)
                        add(hit + offset if hit >= 0 else -1)
                return result
            edge_length = 0
        if not edge_length:
            for tail in self.tails:
                hit = tail.find(needle)
                add(hit + offset if hit >= 0 else -1)
            return result

        edge = head[-edge_length:]
        start = offset - len(edge)
        for tail in self.tails:
            if offset + len(tail) < len(needle):
                add(-1)
                continue
            across = (edge + tail[:width]).find(needle)
            if across >= 0:
                add(start + across)
            else:
                hit = tail.find(needle)
                add(hit + offset if hit >= 0 else -1)
        return result

    def digests(self) -> list[bytes]:
        """SHA-256 of each whole row, encoding text as UTF-8."""
        binary = type(self.prefix) is bytes
        state = sha256(self.prefix if binary else self.prefix.encode("utf-8"))
        out = []
        for tail in self.tails:
            row = state.copy()
            row.update(tail if binary else tail.encode("utf-8"))
            out.append(row.digest())
        return out

    def index(self) -> TailIndex[_Row]:
        return TailIndex(self)


class TailIndex(Generic[_Row]):
    """Sorted index for repeated startswith queries on a PrefixBatch."""

    __slots__ = ("_head", "_keys", "_ids")

    def __init__(self, batch: PrefixBatch[_Row]):
        # All heads match, so ordering by tail is also full-row ordering.
        self._head = batch.prefix
        tails = batch.tails
        self._ids = tuple(sorted(range(len(tails)), key=tails.__getitem__))
        self._keys = tuple(tails[i] for i in self._ids)

    def _range(self, suffix: _Row) -> tuple[int, int]:
        _type(suffix, type(self._head))
        if not suffix:
            return 0, len(self._keys)
        start = bisect_left(self._keys, suffix)
        if start == len(self._keys) or not self._keys[start].startswith(suffix):
            return start, start
        upper = _next_prefix(suffix)
        stop = len(self._keys) if upper is None else bisect_left(self._keys, upper, start)
        return start, stop

    def _whole_range(self, query: _Row) -> tuple[int, int]:
        head = self._head
        _type(query, type(head))
        if len(query) <= len(head):
            return (0, len(self._keys)) if head.startswith(query) else (0, 0)
        return self._range(query[len(head):]) if query.startswith(head) else (0, 0)

    def count(self, query: _Row) -> int:
        """Count whole documents beginning with query."""
        start, stop = self._whole_range(query)
        return stop - start

    def count_tail(self, suffix: _Row) -> int:
        """Count tails with this prefix when the common head is already known."""
        start, stop = self._range(suffix)
        return stop - start

    def ids(self, query: _Row) -> tuple[int, ...]:
        """Original indices in lexicographic whole-document order, stable on ties."""
        start, stop = self._whole_range(query)
        return self._ids[start:stop]


class FactoredBatch(Generic[_Row]):
    """Discover repeated prefixes in existing rows, then search in input order."""

    __slots__ = ("_groups", "_size", "_kind")

    def __init__(self, rows: Iterable[_Row], *, min_prefix: int = 64, min_count: int = 2):
        if __package__:
            from .factor import factor
        else:
            from factor import factor

        groups = factor(rows, min_prefix=min_prefix, min_count=min_count)
        self._groups = tuple((ids, PrefixBatch(head, tails)) for head, ids, tails in groups)
        self._size = sum(len(batch) for ids, batch in self._groups)
        self._kind = type(self._groups[0][1].prefix) if self._groups else None

    def __len__(self) -> int:
        return self._size

    @property
    def groups(self) -> int:
        return len(self._groups)

    @property
    def stored_units(self) -> int:
        """Logical payload in code points or bytes, excluding object overhead."""
        return sum(batch.stored_units for _, batch in self._groups)

    @property
    def total_units(self) -> int:
        """Total length of all complete documents."""
        return sum(batch.total_units for _, batch in self._groups)

    def rows(self) -> list[_Row]:
        out = [None] * self._size
        for ids, batch in self._groups:
            for index, value in zip(ids, batch):
                out[index] = value
        return out

    def find(self, needle: _Row) -> list[int]:
        if self._kind is None:
            if type(needle) not in (str, bytes):
                raise TypeError("needle must be str or bytes")
            return []
        _type(needle, self._kind)
        out = [-1] * self._size
        for ids, batch in self._groups:
            for index, position in zip(ids, batch.find(needle)):
                out[index] = position
        return out

    def digests(self) -> list[bytes]:
        out = [b""] * self._size
        for ids, batch in self._groups:
            for index, digest in zip(ids, batch.digests()):
                out[index] = digest
        return out
