"""Small benchmark controls for trusted row streams and binary document pairs.

An outer transport supplies frame boundaries and ordering. The flat control
does no JSON validation, hashing or wrong-base detection. The streaming zlib
control requires a linear history and checks its trailer only at the end.
The aligned block control accepts arbitrary bytes and uses one independent
zlib stream per block.
"""

from struct import Struct
from typing import Iterator, Sequence
import zlib


def sync_pack(chunks: Sequence[bytes]) -> Iterator[bytes]:
    """Yield one frame per append in a single, complete level-1 zlib stream."""
    if not chunks:
        return
    encoder = zlib.compressobj(1)
    last = len(chunks) - 1
    for index, chunk in enumerate(chunks):
        frame = encoder.compress(chunk) + encoder.flush(zlib.Z_SYNC_FLUSH)
        if index == last:
            frame += encoder.flush(zlib.Z_FINISH)
        yield frame


def sync_unpack(frames: Sequence[bytes]) -> Iterator[bytes]:
    """Yield each decoded append as soon as its complete frame is available."""
    if not frames:
        return
    decoder = zlib.decompressobj()
    last = len(frames) - 1
    for index, frame in enumerate(frames):
        chunk = decoder.decompress(frame)
        if decoder.unused_data or decoder.eof != (index == last):
            raise ValueError("Incomplete zlib stream or trailing bytes")
        yield chunk


_KEEP = Struct(">Q")


def flat_patch(before: tuple[bytes, ...], after: tuple[bytes, ...]) -> bytes:
    """Retain the longest equal row prefix and send the rest verbatim."""
    short, long = (before, after) if len(before) <= len(after) else (after, before)
    keep = len(short)
    # One native tuple comparison covers appends and truncations. On a
    # divergent branch search only ranges beyond the confirmed prefix.
    if short != long[:keep]:
        keep, high = 0, keep
        while keep + 1 < high:
            middle = (keep + high) // 2
            if short[keep:middle] == long[keep:middle]:
                keep = middle
            else:
                high = middle
    return _KEEP.pack(keep) + b"".join(after[keep:])


class FlatLog:
    """Mutable latest version backed by a bytearray and end offsets per row."""

    __slots__ = ("_data", "_ends")

    def __init__(self, start: bytes = b""):
        self._data = bytearray()
        self._ends = [0]
        self.append(start)

    def __len__(self) -> int:
        return len(self._ends) - 1

    @property
    def byte_size(self) -> int:
        return len(self._data)

    def dump(self) -> bytes:
        return bytes(self._data)

    def append(self, payload: bytes) -> None:
        """Append the known suffix of a linear history."""
        if payload and payload[-1] != 10:
            raise ValueError("Incomplete row")
        self._extend(payload)

    def _extend(self, payload: bytes) -> None:
        base = len(self._data)
        self._data.extend(payload)
        pos = 0
        while pos < len(payload):
            pos = payload.find(b"\n", pos) + 1
            self._ends.append(base + pos)

    def apply(self, patch: bytes) -> None:
        """Replace the suffix selected by an eight-byte big-endian row count."""
        if len(patch) < _KEEP.size:
            raise ValueError("Missing prefix length")
        keep, = _KEEP.unpack_from(patch)
        if keep >= len(self._ends):
            raise ValueError("Prefix longer than base")
        if len(patch) > _KEEP.size and patch[-1] != 10:
            raise ValueError("Incomplete row")
        if keep + 1 < len(self._ends):
            del self._data[self._ends[keep]:]
            del self._ends[keep + 1:]
        self._extend(patch[_KEEP.size:])


_BLOCK = 16 * 1024
_LENGTH = Struct(">I")


def aligned_pack(base: bytes, target: bytes) -> bytes:
    """Encode 16 KiB blocks using the base at matching offsets as dictionaries.

    Each independent level-1 zlib stream has a four-byte big-endian compressed
    length. An empty target has no blocks. An outer frame marks the end.
    """
    pieces = []
    for i in range(0, len(target), _BLOCK):
        dictionary = base[i:i + _BLOCK]
        encoder = zlib.compressobj(1, zdict=dictionary)
        frame = encoder.compress(target[i:i + _BLOCK]) + encoder.flush()
        pieces.extend((_LENGTH.pack(len(frame)), frame))
    return b"".join(pieces)


def aligned_unpack(base: bytes, patch: bytes) -> bytes:
    """Restore each stream against the corresponding 16 KiB base block."""
    pieces = []
    pos = offset = 0
    while pos < len(patch):
        if len(patch) - pos < _LENGTH.size:
            raise ValueError("Missing block length")
        size, = _LENGTH.unpack_from(patch, pos)
        pos += _LENGTH.size
        if not 0 < size <= len(patch) - pos:
            raise ValueError("Invalid block length")
        decoder = zlib.decompressobj(zdict=base[offset:offset + _BLOCK])
        block = decoder.decompress(patch[pos:pos + size], _BLOCK + 1)
        pos += size
        if not decoder.eof or decoder.unused_data or not 0 < len(block) <= _BLOCK:
            raise ValueError("Invalid compressed block")
        if pos < len(patch) and len(block) != _BLOCK:
            raise ValueError("Only the last block may be short")
        pieces.append(block)
        offset += _BLOCK
    return b"".join(pieces)
