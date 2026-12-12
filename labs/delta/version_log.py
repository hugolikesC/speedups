"""Persistent logs of JSON objects with reversible branch selection.

Construct versions with ROOT.append/extend, prefix or load. A delta moves
from one exact base to one target by retaining a prefix and appending
complete UTF-8 JSON lines. This module is self-contained on Python 3.10+.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from struct import Struct
from typing import Iterable

_MAGIC = b"JLD1"
_HEADER = Struct(">4sQ32s32s")  # magic, records to keep, base ID, target ID
_EMPTY_ID = sha256(b"JLD1").digest()


def _validate(value, active: set[int]) -> None:
    # Only string keys and exact JSON types round-trip without coercion.
    # Keep an iterator per active container. A recursive walk can reject
    # a record that json.loads and json.dumps both handle on this runtime.
    stack = [(None, iter((value,)), False)]
    while stack:
        marker, children, mapping = stack[-1]
        for item in children:
            if mapping:
                key, item = item
                if type(key) is not str:
                    raise TypeError("A JSON object key must be a string")
            kind = type(item)
            if item is None or kind is str or kind is int or kind is float or kind is bool:
                continue
            if kind is not dict and kind is not list:
                raise TypeError("Expected JSON values")
            child = id(item)
            if child in active:
                raise ValueError("Cyclic JSON input")
            active.add(child)
            nested = iter(item.items()) if kind is dict else iter(item)
            stack.append((child, nested, kind is dict))
            break
        else:
            stack.pop()
            if marker is not None:
                active.remove(marker)


def _line(value: dict, *, from_json: bool = False) -> bytes:
    if type(value) is not dict:
        raise TypeError("Log entries must be JSON objects")
    try:
        # json.loads already produced only JSON types with string keys.
        if not from_json:
            _validate(value, set())
        text = json.dumps(value, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":"))
    except RecursionError as exc:
        raise ValueError("JSON nesting limit exceeded") from exc
    return (text + "\n").encode("utf-8")


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class Cursor:
    """Immutable version. Compare content with equal(), identity with is."""

    _parent: Cursor | None
    _jump: Cursor | None
    _line: bytes
    _count: int
    byte_size: int
    _digest: bytes

    def __len__(self) -> int:
        return self._count

    def __repr__(self) -> str:
        return f"Cursor({self._count} entries, {self.byte_size} bytes)"

    def __copy__(self) -> Cursor:
        return self

    def __deepcopy__(self, memo) -> Cursor:
        return self

    def _push(self, line: bytes) -> Cursor:
        # Two adjacent jumps of equal length w fuse with this event into
        # a jump of length 2*w+1. Otherwise start a fresh length-1 jump.
        jump = self
        j = self._jump
        if j is not None and j._jump is not None:
            if self._count - j._count == j._count - j._jump._count:
                jump = j._jump
        h = sha256(self._digest)
        h.update(line)
        return Cursor(self, jump, line, self._count + 1,
                      self.byte_size + len(line), h.digest())

    def append(self, item: dict) -> Cursor:
        return self._push(_line(item))

    def extend(self, items: Iterable[dict]) -> Cursor:
        node = self
        for item in items:
            node = node.append(item)
        return node

    def prefix(self, count: int) -> Cursor:
        """Select an old prefix without copying any entry."""
        if type(count) is not int or not 0 <= count <= self._count:
            raise ValueError("Invalid prefix length")
        node = self
        while node._count > count:
            j = node._jump
            node = j if j._count >= count else node._parent
        return node

    def _tail(self, count: int) -> list[bytes]:
        node, lines = self, []
        while node._count > count:
            lines.append(node._line)
            node = node._parent
        lines.reverse()
        return lines

    def items(self) -> list[dict]:
        """Materialize a detached copy. Existing versions stay immutable."""
        return [json.loads(line) for line in self._tail(0)]

    def dump(self) -> bytes:
        return b"".join(self._tail(0))


ROOT = Cursor(None, None, b"", 0, 0, _EMPTY_ID)


def shared(a: Cursor, b: Cursor) -> int:
    """Return the length of the longest shared ancestor by identity."""
    n = min(len(a), len(b))
    a, b = a.prefix(n), b.prefix(n)
    while a is not b and a._count:
        # Equal depths always have equal jump lengths. If both jumps
        # land on one node, the fork could be closer. Descend one level.
        if a._jump is b._jump:
            a, b = a._parent, b._parent
        else:
            a, b = a._jump, b._jump
    return len(a)


def common(a: Cursor, b: Cursor) -> int:
    """Return the exact equal prefix length, including unshared entries."""
    n = min(len(a), len(b))
    k = shared(a, b)
    if k == n or a.prefix(k + 1)._line != b.prefix(k + 1)._line:
        return k
    # Seek the end of each block and compare backwards. An early
    # mismatch in an independently rebuilt history need not force a
    # walk over its entire tail. A block pays for both depth lookups.
    start = k + 1
    step = max(8, max(len(a), len(b)).bit_length())
    while start < n:
        end = min(n, start + step)
        left, right = a.prefix(end), b.prefix(end)
        first = end
        while left._count > start:
            if left._line != right._line:
                first = left._count - 1
            left, right = left._parent, right._parent
        if first < end:
            return first
        start = end
        step *= 2
    return n


def equal(a: Cursor, b: Cursor) -> bool:
    """Exact encoded comparison. A matching digest alone is insufficient."""
    if a is b:
        return True
    if len(a) != len(b) or a.byte_size != b.byte_size or a._digest != b._digest:
        return False
    while a is not b:
        if a._line != b._line:
            return False
        a, b = a._parent, b._parent
    return True


def diff(base: Cursor, target: Cursor) -> bytes:
    """Encode an append, a truncation, or a change to another branch."""
    if target._parent is base:
        return _HEADER.pack(_MAGIC, len(base), base._digest, target._digest) + target._line
    if target is base:
        return _HEADER.pack(_MAGIC, len(base), base._digest, base._digest)
    k = common(base, target)
    header = _HEADER.pack(_MAGIC, k, base._digest, target._digest)
    lines = target._tail(k)
    lines.insert(0, header)
    return b"".join(lines)


def _extend_lines(node: Cursor, data: bytes, start: int) -> Cursor:
    while start < len(data):
        end = data.find(b"\n", start)
        if end < 0:
            raise ValueError("Unterminated JSON line")
        line = data[start:end + 1]
        try:
            rebuilt = _line(json.loads(line.decode("utf-8")), from_json=True)
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError("Invalid JSON log entry") from exc
        if rebuilt != line:
            raise ValueError("Expected compact UTF-8 JSON in dump format")
        node = node._push(line)
        start = end + 1
    return node


def load(data: bytes) -> Cursor:
    """Read the exact dump format. Reject normalization and partial lines."""
    if type(data) is not bytes:
        raise TypeError("Expected bytes")
    return _extend_lines(ROOT, data, 0)


def _header(patch: bytes) -> tuple[int, bytes, bytes]:
    if type(patch) is not bytes:
        raise TypeError("Expected a byte delta")
    if len(patch) < _HEADER.size:
        raise ValueError("Truncated log delta")
    magic, keep, before, after = _HEADER.unpack_from(patch)
    if magic != _MAGIC:
        raise ValueError("Unknown log format")
    return keep, before, after


def restore(base: Cursor, patch: bytes, max_bytes: int | None = None) -> Cursor:
    """Verify base, size, complete new records and resulting content ID."""
    keep, before, after = _header(patch)
    if before != base._digest:
        raise ValueError("Incorrect base log")
    return _apply(base, patch, keep, after, max_bytes)


def _apply(base: Cursor, patch: bytes, keep: int, after: bytes,
           max_bytes: int | None) -> Cursor:
    node = base.prefix(keep)
    if max_bytes is not None:
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError("Invalid size limit")
        if node.byte_size + len(patch) - _HEADER.size > max_bytes:
            raise ValueError("Restored log exceeds size limit")
    node = _extend_lines(node, patch, _HEADER.size)
    if node._digest != after:
        raise ValueError("Log delta failed its integrity check")
    return node


class Archive:
    """Receiver retaining named revisions for future branch updates.

    Retain one cursor per distinct encoded version. Explicitly discard
    obsolete bases when no pending patch depends on them.
    """

    def __init__(self, base: Cursor = ROOT):
        self._known = {base._digest: base}

    def __len__(self) -> int:
        return len(self._known)

    def add(self, cursor: Cursor) -> Cursor:
        """Return the canonical stored cursor, checking duplicate content."""
        other = self._known.setdefault(cursor._digest, cursor)
        if other is not cursor and not equal(other, cursor):
            raise ValueError("Ambiguous log digest")
        return other

    def discard(self, cursor: Cursor) -> None:
        other = self._known.get(cursor._digest)
        if other is not None and equal(other, cursor):
            del self._known[cursor._digest]

    def apply(self, patch: bytes, max_bytes: int | None = None) -> Cursor:
        """Find the parent from the frame. Only commit a validated version."""
        keep, before, after = _header(patch)
        base = self._known.get(before)
        if base is None:
            raise ValueError("Missing base log")
        node = _apply(base, patch, keep, after, max_bytes)
        return self.add(node)
