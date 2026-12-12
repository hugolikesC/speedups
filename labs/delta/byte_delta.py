"""Exact binary deltas between two versions of a document.

encode(base, target) -> patch
decode(base, patch, *, max_output_size=...) -> target
DeltaIndex(base).encode(target) reuses the base digest and sparse anchors.

The wire format uses big-endian integers. Header fields in order are
four magic/version bytes, a one-byte mode, two uint32 lengths (base and
target), and the first 16 bytes of each document's SHA-256 digest in the
same order. A uint32 CRC-32 of the header followed by the body sits
between them. These checks detect accidental damage. They do not authenticate the sender.

Mode 0 stores the literal target. Mode 1 stores a strictly smaller body.
Each uint32 command has a nonzero length in its lower 31 bits. A clear
top bit appends that many literal bytes from the patch. A set top bit
appends a range from the base, with its uint32 offset following the
command. Copies must be at least 16 bytes and adjacent literals are
invalid. The entire body must be consumed.
"""

from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from struct import Struct
from zlib import crc32

__all__ = ["DEFAULT_MAX_OUTPUT", "DeltaError", "DeltaIndex", "encode", "decode"]

DEFAULT_MAX_OUTPUT = 64 * 1024 * 1024
_MAGIC = b"BDL1"
_LITERAL, _DELTA = 0, 1
_HEADER = Struct(">4sBII16s16s")
_WORD = Struct(">I")
_PAIR = Struct(">II")
_START = _HEADER.size + _WORD.size
_COPY = 1 << 31
_MAX_DOCUMENT = _COPY - 1
_ANCHOR = 24
_MIN_COPY = 16
_STRIDE = 512
_MAX_BLOCKS = 65_536


class DeltaError(ValueError):
    """Invalid, damaged, oversized or incompatible byte delta."""


def _document(data: bytes, name: str) -> bytes:
    if not isinstance(data, bytes):
        raise TypeError(f"{name} must be bytes")
    # Subclasses may redefine equality, length, indexing and slicing.
    if type(data) is not bytes:
        data = memoryview(data).tobytes()
    if len(data) > _MAX_DOCUMENT:
        raise ValueError(f"{name} exceeds the format limit")
    return data


def _digest(data: bytes) -> bytes:
    return sha256(data).digest()[:16]


def _forward(base: bytes, i: int, target: memoryview, j: int, limit: int) -> int:
    """Match up to limit bytes, using native range comparisons."""
    if not limit or base[i] != target[j]:
        return 0
    if base.startswith(target[j:j+limit], i):
        return limit
    left, right = 1, min(limit, 128)
    while right < limit and base.startswith(target[j+left:j+right], i+left):
        left, right = right, min(limit, right * 2)
    while right > left + 96:
        mid = (left + right) // 2
        if base.startswith(target[j+left:j+mid], i+left):
            left = mid
        else:
            right = mid
    # The most significant differing bit gives the first changed byte
    # without a Python loop over this short final interval.
    diff = (int.from_bytes(base[i+left:i+right], "big")
            ^ int.from_bytes(target[j+left:j+right], "big"))
    return right - (diff.bit_length()+7)//8


def _backward(base: bytes, i: int, target: memoryview, j: int, limit: int) -> int:
    """Match bytes immediately before the two given positions."""
    if not limit or base[i-1] != target[j-1]:
        return 0
    if base.endswith(target[j-limit:j], 0, i):
        return limit
    left, right = 1, min(limit, 128)
    while right < limit and base.endswith(target[j-right:j-left], 0, i-left):
        left, right = right, min(limit, right * 2)
    while right > left + 96:
        mid = (left + right) // 2
        if base.endswith(target[j-mid:j-left], 0, i-left):
            left = mid
        else:
            right = mid
    diff = (int.from_bytes(base[i-right:i-left], "little")
            ^ int.from_bytes(target[j-right:j-left], "little"))
    return right - (diff.bit_length()+7)//8


def _nearby(base: bytes, expected: int, target: bytes, pos: int, end: int):
    """Prefer early seeds, then use a longer probe to distinguish repeated lines."""
    for skip in (1, 0, 4, 16, 32, 128, 384):
        j = pos + skip
        if j + _ANCHOR > end:
            continue
        probe = target[j:min(end, j+160)]
        guess = expected + skip
        if base.startswith(probe, guess):
            return guess, j
        radius = max(128, 2*skip)
        low, high = max(0, guess-radius), guess+radius
        i = base.find(probe, low, high+len(probe))
        if i >= 0:
            return i, j
        if len(probe) > _ANCHOR:
            small = probe[:_ANCHOR]
            if base.startswith(small, guess):
                return guess, j
            i = base.find(small, guess, high+_ANCHOR)
            if i >= 0:
                return i, j
            i = base.rfind(small, low, guess+_ANCHOR)
            if i >= 0:
                return i, j
    return None


def _positions(data: bytes, start: int, end: int, stride: int, marker: bytes):
    """Use an absolute grid and a byte marker to resynchronize shifted blocks."""
    stop = end - _ANCHOR + 1
    p = start - start % stride
    while p < stop:
        if p >= start:
            yield p
        q = data.find(marker, max(p, start), min(p+stride, stop))
        if q >= 0 and q != p:
            yield q
        p += stride


def _restore(base: bytes, body: memoryview, size: int) -> bytes:
    output = BytesIO()
    source = memoryview(base)
    pos = total = 0
    last_literal = False
    while pos < len(body):
        if len(body) - pos < 4:
            raise DeltaError("truncated command")
        command = _WORD.unpack_from(body, pos)[0]
        pos += 4
        length = command & _MAX_DOCUMENT
        if not length or length > size - total:
            raise DeltaError("invalid command length")
        if command & _COPY:
            if length < _MIN_COPY or len(body) - pos < 4:
                raise DeltaError("invalid copy command")
            offset = _WORD.unpack_from(body, pos)[0]
            pos += 4
            if offset + length > len(base):
                raise DeltaError("copy exceeds base")
            output.write(source[offset:offset+length])
            last_literal = False
        else:
            if last_literal or length > len(body) - pos:
                raise DeltaError("invalid literal command")
            output.write(body[pos:pos+length])
            pos += length
            last_literal = True
        total += length
    if total != size:
        raise DeltaError("incomplete output")
    return output.getvalue()


class DeltaIndex:
    """Reusable base for encoding and restoring independent document versions.

    Sparse anchor lookup is built lazily. Simple edits only require local
    comparisons. No patch depends on another target or on the search policy.
    """

    __slots__ = ("_base", "_base_hash", "_anchors", "_stride", "_marker")

    def __init__(self, base: bytes):
        base = _document(base, "base")
        self._base = base
        self._base_hash = _digest(base)
        self._anchors = None
        self._stride = max(_STRIDE, (len(base) + _MAX_BLOCKS - 1) // _MAX_BLOCKS)
        self._marker = b"\n"

    def _global(self, target: bytes, start: int, end: int, expected: int):
        if self._anchors is None:
            sample = self._base[:8192]
            # Prefer the newline in ordinary text. In single-line text or
            # binary records, choose a sparse marker seen in the sample.
            if sample.count(b"\n") < 2:
                choices = [bytes([b]) for b in sorted(set(sample))]
                self._marker = min(choices, key=lambda s: abs(sample.count(s) - 24))
            anchors = {}
            for i in _positions(self._base, 0, len(self._base), self._stride, self._marker):
                anchors.setdefault(self._base[i:i+_ANCHOR], i)
            self._anchors = anchors
        for j in (start, start + (-expected % self._stride)):
            if j + _ANCHOR <= end:
                i = self._anchors.get(target[j:j+_ANCHOR])
                if i is not None:
                    return i, j
        for j in _positions(target, start, end, self._stride, self._marker):
            i = self._anchors.get(target[j:j+_ANCHOR])
            if i is not None:
                return i, j
        return None

    def _body(self, target: bytes) -> tuple[int, bytes]:
        base = self._base
        size = len(target)
        limit = min(len(base), size)
        if limit < _MIN_COPY:
            return _LITERAL, target
        view = memoryview(target)
        prefix = _forward(base, 0, view, 0, limit)
        if prefix < _MIN_COPY:
            prefix = 0
        suffix = _backward(base, len(base), view, size, limit - prefix)
        if suffix < _MIN_COPY:
            suffix = 0
        end = size - suffix
        body = BytesIO()
        if prefix:
            body.write(_PAIR.pack(_COPY | prefix, 0))
        pos = expected = prefix
        gap = step = length = 0
        while end - pos >= _ANCHOR:
            # Regularly spaced changes in records often repeat the last
            # literal and copy lengths. Every proposed copy is compared.
            i, j = expected + step, pos + gap
            if (length and j+length < end and 0 <= i and i+length < len(base)
                    and base[i+length] != target[j+length]
                    and (not gap or not i or base[i-1] != target[j-1])
                    and base.startswith(view[j:j+length], i)):
                left, offset = j, i
            else:
                found = _nearby(base, expected, target, pos, end)
                if found is None:
                    found = self._global(target, pos, end, expected)
                    if found is None:
                        break
                i, j = found
                back = _backward(base, i, view, j, min(i, j-pos))
                ahead = _forward(base, i+_ANCHOR, view, j+_ANCHOR,
                                 min(len(base)-i, end-j) - _ANCHOR)
                left, offset = j-back, i-back
                gap, step = left-pos, offset-expected
                length = back + _ANCHOR + ahead
            if gap:
                body.write(_WORD.pack(gap))
                body.write(view[pos:left])
            body.write(_PAIR.pack(_COPY | length, offset))
            expected, pos = offset+length, left+length
        if not suffix and not body.tell():
            return _LITERAL, target
        if end > pos:
            body.write(_WORD.pack(end-pos))
            body.write(view[pos:end])
        if suffix:
            body.write(_PAIR.pack(_COPY | suffix, len(base)-suffix))
        if body.tell() >= size:
            return _LITERAL, target
        return _DELTA, body.getvalue()

    def encode(self, target: bytes) -> bytes:
        """Return a self-contained patch relative to this exact base."""
        target = _document(target, "target")
        if target == self._base and len(target) >= _MIN_COPY:
            mode, body = _DELTA, _PAIR.pack(_COPY | len(target), 0)
            target_hash = self._base_hash
        else:
            mode, body = self._body(target)
            target_hash = _digest(target)
        head = _HEADER.pack(_MAGIC, mode, len(self._base), len(target),
                            self._base_hash, target_hash)
        check = _WORD.pack(crc32(body, crc32(head)))
        return b"".join((head, check, body))

    def decode(self, patch: bytes, *, max_output_size: int = DEFAULT_MAX_OUTPUT) -> bytes:
        """Restore bytes with a hard, caller-configurable output limit."""
        if type(max_output_size) is not int:
            raise TypeError("max_output_size must be an integer")
        if max_output_size < 0:
            raise ValueError("max_output_size must be nonnegative")
        if not isinstance(patch, bytes):
            raise TypeError("patch must be bytes")
        if type(patch) is not bytes:
            patch = memoryview(patch).tobytes()
        if len(patch) < _START:
            raise DeltaError("truncated header")
        magic, mode, base_size, size, base_hash, target_hash = _HEADER.unpack_from(patch)
        if magic != _MAGIC or mode not in (_LITERAL, _DELTA):
            raise DeltaError("unknown version or mode")
        if size > min(max_output_size, _MAX_DOCUMENT):
            raise DeltaError("output exceeds size limit")
        if base_size != len(self._base) or base_hash != self._base_hash:
            raise DeltaError("base mismatch")
        body = memoryview(patch)[_START:]
        if (mode == _LITERAL and len(body) != size) or (mode == _DELTA and len(body) >= size):
            raise DeltaError("invalid body size")
        check = _WORD.unpack_from(patch, _HEADER.size)[0]
        if crc32(body, crc32(patch[:_HEADER.size])) != check:
            raise DeltaError("patch checksum mismatch")
        if (mode == _DELTA and size == base_size and size >= _MIN_COPY
                and target_hash == base_hash and len(body) == 8
                and _PAIR.unpack_from(body) == (_COPY | size, 0)):
            return self._base
        result = bytes(body) if mode == _LITERAL else _restore(self._base, body, size)
        if _digest(result) != target_hash:
            raise DeltaError("output checksum mismatch")
        return result


def encode(base: bytes, target: bytes) -> bytes:
    """Encode a document as a patch against its previous version."""
    return DeltaIndex(base).encode(target)


def decode(base: bytes, patch: bytes, *, max_output_size: int = DEFAULT_MAX_OUTPUT) -> bytes:
    """Restore target from base and patch. Reject wrong bases and damaged data."""
    return DeltaIndex(base).decode(patch, max_output_size=max_output_size)
