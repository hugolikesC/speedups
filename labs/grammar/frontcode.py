"""Indexed lossless archives of byte records. See frontcode.md for formats."""
from array import array
from bisect import bisect_right
from collections.abc import Iterator
from operator import index
from struct import Struct
import zlib

if __package__:
    from ._byte_inputs import exact_bytes
else:
    from _byte_inputs import exact_bytes


_HEADER = Struct("<4sI")
_ENTRY = Struct("<IQB")
_CRC = Struct("<I")
_MAGIC = b"FCD1"
_SHARED = b"FCP1"
_REVERSED = b"FCR1"
_SUFFIX = b"FCS1"
_PREFIX = Struct("<II")
_ROWS = 128
_LIMIT = 1 << 20
_WIRE = _LIMIT + 3 * _ROWS
_FIXED, _LENGTHS, _FRONT, _REPEAT, _ZLIB = 0, 1, 2, 3, 4


def _require(ok: bool) -> None:
    if not ok:
        raise ValueError("invalid front-coded archive")


def _put(buf: bytearray, n: int) -> None:
    while n >= 128:
        buf.append((n & 127) | 128)
        n >>= 7
    buf.append(n)


def _take(buf: bytes, pos: int) -> tuple[int, int]:
    n = 0
    for shift in (0, 7, 14):
        _require(pos < len(buf))
        b = buf[pos]
        pos += 1
        n |= (b & 127) << shift
        if b < 128:
            _require((not shift or b != 0) and n <= _LIMIT)
            return n, pos
    raise ValueError("invalid front-coded length")


def _common(a: bytes, b: bytes) -> int:
    # The known equal part can be omitted from the next comparison.
    end = min(len(a), len(b))
    if not end or a[0] != b[0]:
        return 0
    lo = 1
    while lo < end:
        mid = (lo + end + 1) // 2
        if a.startswith(b[lo:mid], lo):
            lo = mid
        else:
            end = mid - 1
    return lo


def _front(rows: list[bytes], unique: list[bytes]) -> bytes:
    buf = bytearray([len(unique)-1])
    if unique != rows:
        buf[0] |= 128
        positions = {word: i for i, word in enumerate(unique)}
        buf.extend(map(positions.__getitem__, rows))
    previous = b""
    for i, word in enumerate(unique):
        prefix = _common(previous, word) if i else 0
        if i:
            _put(buf, prefix)
        _put(buf, len(word)-prefix)
        buf.extend(word[prefix:])
        previous = word
    return bytes(buf)


def _block(rows: list[bytes]) -> tuple[int, bytes]:
    if len(rows) == 1 and len(rows[0]) > _LIMIT:
        # Store an oversized record literally. It cannot cause expansion.
        return _REPEAT, rows[0]
    unique = sorted(set(rows))
    if len(unique) == 1:
        kind, data = _REPEAT, unique[0]
    else:
        if all(len(x) == len(rows[0]) for x in rows):
            kind, data = _FIXED, b"".join(rows)
        else:
            buf = bytearray()
            for x in rows:
                _put(buf, len(x))
                buf.extend(x)
            kind, data = _LENGTHS, bytes(buf)
        # A later distinct sorted word needs two lengths and a nonempty
        # suffix. Skip building a dictionary that cannot improve on literals.
        lower = 2 + len(unique[0]) + 3 * (len(unique)-1)
        if len(unique) < len(rows):
            lower += len(rows)
        if lower < len(data):
            front = _front(rows, unique)
            if len(front) < len(data):
                kind, data = _FRONT, front
    if len(data) >= 64:
        compressed = zlib.compress(data, 1)
        if len(compressed) < len(data):
            return kind | _ZLIB, compressed
    return kind, data


def _common_end(records: list[bytes], reverse: bool) -> bytes:
    # A short probe avoids comparing long records when it cannot help.
    if len(records) <= _ROWS:
        return b""
    if reverse:
        common = min(records, key=len)
        probe = common[-32:]
        if len(probe) < 32:
            return b""
        for x in records:
            if x is common or x.endswith(common):
                continue
            if not x.endswith(probe):
                return b""
            # Only a shorter common suffix needs a fresh comparison.
            length = _common(common[::-1], x[::-1])
            common = common[-length:]
        return common[::-1]
    probe = records[0][:32]
    if len(probe) != 32 or not all(len(x) <= _LIMIT and x.startswith(probe) for x in records):
        return b""
    # The lexicographic extremes have exactly the global common prefix.
    lo, hi = min(records), max(records)
    return lo if lo == hi else lo[:_common(lo, hi)]


def encode(records: list[bytes], *, reverse: bool = False) -> bytes:
    """Archive records in input order. Set reverse=True to share suffixes."""
    if len(records) > 0xffffffff:
        raise ValueError("FCD1 count exceeds 32 bits")
    if not all(type(x) is bytes for x in records):
        records = [exact_bytes(x, "expected bytes records") for x in records]
    if reverse and any(len(x) > _LIMIT for x in records):
        reverse = False  # Preserve oversized records literally, without mirroring them.
    prefix = _common_end(records, reverse)
    if reverse:
        magic = _SUFFIX if prefix else _REVERSED
    else:
        magic = _SHARED if prefix else _MAGIC
    directory = bytearray()
    payload = bytearray()
    start = 0
    while start < len(records):
        stop, size = start, 0
        limit = min(start + _ROWS, len(records))
        while stop < limit:
            record = records[stop]
            if stop > start and size + len(record) > _LIMIT:
                break
            size += len(record)
            stop += 1
        rows = records[start:stop]
        if reverse:
            # Start immediately before the common suffix, including when
            # the suffix is empty or consumes the entire record.
            first = -1 - len(prefix)
            rows = [x[first::-1] for x in rows]
        elif prefix:
            rows = [x[len(prefix):] for x in rows]
        kind, data = _block(rows)
        payload.extend(data)
        directory.extend(_ENTRY.pack(stop, len(payload), kind))
        start = stop
    out = bytearray(_HEADER.pack(magic, len(directory) // _ENTRY.size))
    if prefix:
        stored = min(prefix, zlib.compress(prefix, 1), key=len)
        out.extend(_PREFIX.pack(len(prefix), len(stored)))
        out.extend(stored)
    checksum = zlib.crc32(payload, zlib.crc32(directory, zlib.crc32(out)))
    return b"".join((out, directory, payload, _CRC.pack(checksum)))


def _inflate(data: bytes, limit: int) -> bytes:
    stream = zlib.decompressobj()
    try:
        out = stream.decompress(data, limit + 1)
    except zlib.error as exc:
        raise ValueError("invalid deflate stream") from exc
    _require(len(out) <= limit and stream.eof and
             not stream.unused_data and not stream.unconsumed_tail)
    return out


class _Fixed:
    """Keep one decoded buffer, so sparse reads copy just the requested row."""
    __slots__ = ("data", "count", "width")

    def __init__(self, data: bytes, count: int):
        self.width, extra = divmod(len(data), count)
        _require(not extra and len(data) <= _LIMIT)
        self.data, self.count = data, count

    def __getitem__(self, i: int) -> bytes:
        start = i * self.width
        return self.data[start:start+self.width]

    def __iter__(self) -> Iterator[bytes]:
        for i in range(self.count):
            yield self[i]


def _expand(kind: int, data: bytes, count: int) -> tuple[bytes, ...] | _Fixed:
    if kind & _ZLIB:
        data = _inflate(data, _WIRE)
    if kind == _REPEAT and count == 1:
        return (data,)
    kind &= 3
    if kind == _REPEAT:
        _require(len(data) * count <= _LIMIT)
        return (data,) * count
    if kind == _FIXED:
        return _Fixed(data, count)
    order = None
    pos, distinct = 0, count
    if kind == _FRONT:
        _require(bool(data))
        pos, distinct = 1, (data[0] & 127) + 1
        _require(2 <= distinct <= count)
        if data[0] & 128:
            pos += count
            order = data[1:pos]
            _require(len(order) == count and set(order) == set(range(distinct)))
        else:
            _require(distinct == count)
    words = []
    previous = b""
    total = 0
    for i in range(distinct):
        prefix = 0
        if kind == _FRONT and i:
            prefix, pos = _take(data, pos)
            _require(prefix <= len(previous))
        length, pos = _take(data, pos)
        total += prefix + length
        _require(total <= _LIMIT and pos + length <= len(data))
        word = previous[:prefix] + data[pos:pos+length]
        if kind == _FRONT and i:
            _require(word > previous)
        words.append(word)
        previous = word
        pos += length
    _require(pos == len(data))
    if order is None:
        return tuple(words)
    result = tuple(map(words.__getitem__, order))
    _require(sum(map(len, result)) <= _LIMIT)
    return result


class Archive:
    """Read-only records with independently decoded blocks and a one-block cache."""

    def __init__(self, blob: bytes):
        blob = exact_bytes(blob, "expected a bytes archive")
        end = len(blob) - _CRC.size
        _require(end >= _HEADER.size)
        magic, blocks = _HEADER.unpack_from(blob)
        directory = _HEADER.size
        _require(magic in (_MAGIC, _SHARED, _REVERSED, _SUFFIX))
        _require(directory + blocks * _ENTRY.size <= end)
        _require(zlib.crc32(memoryview(blob)[:end]) == _CRC.unpack_from(blob, end)[0])
        self._reverse = magic in (_REVERSED, _SUFFIX)
        self._shared = b""
        if magic in (_SHARED, _SUFFIX):
            _require(directory + _PREFIX.size <= end and blocks > 0)
            size, stored = _PREFIX.unpack_from(blob, directory)
            directory += _PREFIX.size
            _require(0 < stored <= size <= _LIMIT and directory + stored <= end)
            prefix = blob[directory:directory+stored]
            self._shared = prefix if size == stored else _inflate(prefix, size)
            _require(len(self._shared) == size)
            if self._reverse:
                self._shared = self._shared[::-1]
            directory += stored
        offset = directory + blocks * _ENTRY.size
        _require(offset <= end)
        self._directory = directory
        ends = array("I" if array("I").itemsize >= 4 else "L")
        last, start = 0, 0
        for i in range(blocks):
            stop, until, kind = _ENTRY.unpack_from(blob, directory + i * _ENTRY.size)
            count, size = stop - last, until - start
            _require(1 <= count <= _ROWS and 0 <= kind < 8 and size >= 0)
            _require(size <= _WIRE or (magic == _MAGIC and kind == _REPEAT and count == 1))
            _require(offset + until <= end)
            if kind == _FIXED:
                _require(size % count == 0 and size + len(self._shared)*count <= _LIMIT)
            if kind == _REPEAT and (count > 1 or magic != _MAGIC):
                _require((size + len(self._shared))*count <= _LIMIT)
            ends.append(stop)
            last, start = stop, until
        _require(offset + start == end)
        self._blob = blob
        self._base = offset
        self._ends = ends
        self._cached = (-1, ())

    def __len__(self) -> int:
        return self._ends[-1] if self._ends else 0

    def _read(self, block: int) -> tuple[bytes, ...] | _Fixed:
        cached, values = self._cached
        if block == cached:
            return values
        pos = self._directory + block * _ENTRY.size
        stop, end, kind = _ENTRY.unpack_from(self._blob, pos)
        last, start = _ENTRY.unpack_from(self._blob, pos - _ENTRY.size)[:2] if block else (0, 0)
        data = self._blob[self._base+start:self._base+end]
        values = _expand(kind, data, stop-last)
        if self._shared or self._reverse:
            size = len(values.data) if isinstance(values, _Fixed) else sum(map(len, values))
            _require(len(self._shared) * (stop-last) + size <= _LIMIT)
        self._cached = (block, values)
        return values

    def _locate(self, i: int) -> tuple[int, int, int]:
        i = index(i)
        if i < 0:
            i += len(self)
        if not 0 <= i < len(self):
            raise IndexError("record index out of range")
        block = bisect_right(self._ends, i)
        start = self._ends[block-1] if block else 0
        return i, block, start

    def length(self, i: int) -> int:
        """Return byte length without copying an oversized literal."""
        i, block, start = self._locate(i)
        pos = self._directory + block * _ENTRY.size
        stop, end, kind = _ENTRY.unpack_from(self._blob, pos)
        if kind in (_REPEAT, _FIXED):
            first = _ENTRY.unpack_from(self._blob, pos - _ENTRY.size)[1] if block else 0
            size = end - first
            if kind == _FIXED:
                size //= stop - start
        else:
            values = self._read(block)
            size = values.width if isinstance(values, _Fixed) else len(values[i-start])
        return len(self._shared) + size

    def __getitem__(self, i: int) -> bytes:
        i, block, start = self._locate(i)
        # Uncompressed fixed-width records have a direct offset.
        pos = self._directory + block * _ENTRY.size
        if self._blob[pos + _ENTRY.size - 1] == _FIXED:
            stop, end, _ = _ENTRY.unpack_from(self._blob, pos)
            first = _ENTRY.unpack_from(self._blob, pos - _ENTRY.size)[1] if block else 0
            width = (end - first) // (stop - start)
            at = self._base + first + (i - start)*width
            row = self._blob[at:at+width]
        else:
            row = self._read(block)[i-start]
        return row[::-1] + self._shared if self._reverse else self._shared + row

    def __iter__(self) -> Iterator[bytes]:
        for i in range(len(self._ends)):
            if self._reverse:
                for head in self._read(i):
                    yield head[::-1] + self._shared
            elif self._shared:
                for tail in self._read(i):
                    yield self._shared + tail
            else:
                yield from self._read(i)
