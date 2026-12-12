"""Immutable fixed-size binary snapshots for small writes at known offsets.

Only pages touched by a write and the paths to them are copied. Diff can
skip physically shared subtrees. Use byte_delta.py for variable-length
documents or when only flat before/after bytes are available.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from struct import Struct
from typing import Iterable, NamedTuple
from zlib import crc32
import re

PAGE = 4096
_FAN = 16
_MAGIC = b"PGD1"
_HEADER = Struct(">4sQ32s32s")
_CRC = Struct(">I")
_START = _HEADER.size + _CRC.size
_RUN = Struct(">QH")
_GAP = re.compile(b"\0{11,}")


class _Block(NamedTuple):
    value: bytes | tuple[_Block, ...]
    digest: bytes


def _leaf(data: bytes) -> _Block:
    h = sha256(b"\0")
    h.update(data)
    return _Block(data, h.digest())


def _branch(nodes) -> _Block:
    h = sha256(b"\1")
    h.update(b"".join(node.digest for node in nodes))
    return _Block(tuple(nodes), h.digest())


def _update(node: _Block, shift: int, changes: list[tuple[int, _Block]]) -> _Block:
    if shift == 0:
        return changes[0][1]
    shift -= 4
    groups = {}
    for pair in changes:
        groups.setdefault((pair[0] >> shift) & 15, []).append(pair)
    children = list(node.value)
    for slot, group in groups.items():
        children[slot] = _update(children[slot], shift, group)
    return _branch(children)


def _leaves(node: _Block):
    if type(node.value) is bytes:
        yield node.value
    else:
        for child in node.value:
            yield from _leaves(child)


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class Snapshot:
    """A byte sequence with persistent fixed-length writes and half-open reads."""

    _root: _Block
    _shift: int
    _size: int

    @classmethod
    def from_bytes(cls, data: bytes) -> Snapshot:
        if type(data) is not bytes:
            raise TypeError("Expected bytes")
        nodes = [_leaf(data[i:i+PAGE]) for i in range(0, len(data), PAGE)]
        shift = 0
        while len(nodes) > 1:
            nodes = [_branch(nodes[i:i+_FAN]) for i in range(0, len(nodes), _FAN)]
            shift += 4
        return cls(nodes[0] if nodes else _leaf(b""), shift, len(data))

    def __len__(self) -> int:
        return self._size

    def _page(self, index: int) -> bytes:
        node, shift = self._root, self._shift
        while shift:
            shift -= 4
            node = node.value[(index >> shift) & 15]
        return node.value

    def read(self, start: int = 0, stop: int | None = None) -> bytes:
        if stop is None:
            stop = self._size
        if type(start) is not int or type(stop) is not int or not 0 <= start <= stop <= self._size:
            raise ValueError("Invalid range")
        if start == stop:
            return b""
        if start == 0 and stop == self._size:
            return self.dump()
        first, left = divmod(start, PAGE)
        last = (stop - 1) // PAGE
        right = stop - last * PAGE
        if first == last:
            return self._page(first)[left:right]
        parts = [self._page(first)[left:]]
        parts.extend(self._page(i) for i in range(first + 1, last))
        parts.append(self._page(last)[:right])
        return b"".join(parts)

    def dump(self) -> bytes:
        return b"".join(_leaves(self._root))

    def write(self, offset: int, data: bytes) -> Snapshot:
        return self.update(((offset, data),))

    def update(self, writes: Iterable[tuple[int, bytes]]) -> Snapshot:
        """Apply all writes in order. Overlaps take their last supplied value."""
        return self._commit(writes, False)[0]

    def transact(self, writes: Iterable[tuple[int, bytes]]) -> tuple[Snapshot, bytes]:
        """Return a new version and the same delta as diff, using write bounds."""
        return self._commit(writes, True)

    def _commit(self, writes, encode):
        dirty = {}
        for offset, payload in writes:
            if type(payload) is not bytes:
                raise TypeError("Expected a byte string")
            if type(offset) is not int or not 0 <= offset <= self._size - len(payload):
                raise ValueError("Write outside snapshot")
            pos = 0
            while pos < len(payload):
                page, left = divmod(offset + pos, PAGE)
                take = min(PAGE - left, len(payload) - pos)
                entry = dirty.get(page)
                if entry is None:
                    old = self._page(page)
                    buf = bytearray(old)
                    lo, hi = left, left + take
                else:
                    old, buf, lo, hi = entry
                    lo, hi = min(lo, left), max(hi, left + take)
                buf[left:left+take] = payload[pos:pos+take]
                dirty[page] = old, buf, lo, hi
                pos += take
        changes, pieces = [], []
        for page in sorted(dirty) if encode else dirty:
            old, buf, lo, hi = dirty[page]
            if buf == old:
                continue
            data = bytes(buf)
            changes.append((page, _leaf(data)))
            if encode:
                pieces.extend(_runs(page * PAGE + lo, old[lo:hi], data[lo:hi]))
        target = self
        if changes:
            root = _update(self._root, self._shift, changes)
            target = Snapshot(root, self._shift, self._size)
        return target, _frame(self, target, b"".join(pieces)) if encode else None


def _different(a: _Block, b: _Block, shift: int, first: int):
    if a is b:
        return
    if shift == 0:
        if a.value != b.value:
            yield first, a.value, b.value
        return
    shift -= 4
    for j, (left, right) in enumerate(zip(a.value, b.value)):
        if left is not right:
            yield from _different(left, right, shift, first + (j << shift))


def equal(a: Snapshot, b: Snapshot) -> bool:
    if a is b:
        return True
    if len(a) != len(b) or a._root.digest != b._root.digest:
        return False
    return next(_different(a._root, b._root, a._shift, 0), None) is None


def _runs(start: int, old: bytes, new: bytes):
    # The two inputs are unequal. Locate the first and last changed byte
    # with one bounded page-wide XOR. Split at gaps longer than a header.
    mask = int.from_bytes(old, "little") ^ int.from_bytes(new, "little")
    left = ((mask & -mask).bit_length() - 1) // 8
    right = (mask.bit_length() + 7) // 8
    if right - left > _RUN.size + 2:
        bits = mask.to_bytes(right, "little")
        for gap in _GAP.finditer(bits, left):
            yield _RUN.pack(start + left, gap.start() - left)
            yield new[left:gap.start()]
            left = gap.end()
    yield _RUN.pack(start + left, right - left)
    yield new[left:right]


def diff(base: Snapshot, target: Snapshot) -> bytes:
    if len(base) != len(target):
        raise ValueError("This format requires equal-length snapshots")
    changes = _different(base._root, target._root, base._shift, 0)
    body = b"".join(part for i, a, b in changes for part in _runs(i * PAGE, a, b))
    return _frame(base, target, body)


def _frame(base: Snapshot, target: Snapshot, body: bytes) -> bytes:
    header = _HEADER.pack(_MAGIC, len(base), base._root.digest, target._root.digest)
    return header + _CRC.pack(crc32(body, crc32(header))) + body


def _writes(patch: bytes, size: int):
    pos = _START
    previous_end = 0
    while pos < len(patch):
        if len(patch) - pos < _RUN.size:
            raise ValueError("Incomplete write header")
        start, n = _RUN.unpack_from(patch, pos)
        pos += _RUN.size
        if (not n or n > len(patch) - pos or start < previous_end
                or start + n > size or start % PAGE + n > PAGE):
            raise ValueError("Invalid write range")
        yield start, patch[pos:pos+n]
        pos += n
        previous_end = start + n


def restore(base: Snapshot, patch: bytes, max_bytes: int | None = None) -> Snapshot:
    if type(patch) is not bytes:
        raise TypeError("Expected a byte patch")
    if len(patch) < _START:
        raise ValueError("Missing page header")
    magic, size, before, after = _HEADER.unpack_from(patch)
    if magic != _MAGIC or size != len(base) or before != base._root.digest:
        raise ValueError("Unexpected format or base")
    if max_bytes is not None and (type(max_bytes) is not int or size > max_bytes):
        raise ValueError("Invalid or exceeded byte limit")
    count = (size + PAGE - 1) // PAGE
    if len(patch) > _START + size + count * _RUN.size:
        raise ValueError("Oversize patch")
    check = _CRC.unpack_from(patch, _HEADER.size)[0]
    actual = crc32(memoryview(patch)[_START:], crc32(patch[:_HEADER.size]))
    if check != actual:
        raise ValueError("Patch checksum mismatch")
    result = base.update(_writes(patch, size))
    if result._root.digest != after:
        raise ValueError("Restored snapshot mismatch")
    return result
