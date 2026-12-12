"""Seekable column frames. A projection only reads the selected fields."""
import zlib

if __package__:
    from .columnpack import Column, Table, encode
    from .jsonio import dumps, loads
else:
    from columnpack import Column, Table, encode
    from jsonio import dumps, loads

MAGIC = b'SJ1I\n'


def inflate(data):
    """Read exactly one complete zlib stream."""
    obj = zlib.decompressobj()
    try:
        raw = obj.decompress(data) + obj.flush()
    except zlib.error as exc:
        raise ValueError('invalid zlib body') from exc
    if not obj.eof or obj.unused_data or obj.unconsumed_tail:
        raise ValueError('truncated or trailing zlib data')
    return raw


def frame(wire, *, compress=True):
    """Serialize an encoded column table. Negative lengths mark zlib frames."""
    count, columns = wire
    header = {}
    blobs = []
    for key, spec in columns.items():
        raw = dumps(spec)
        packed = zlib.compress(raw, 1) if compress and len(raw) >= 64 else raw
        # Include the spelling of the signed length in the directory.
        if len(packed) + len(str(-len(packed))) < len(raw) + len(str(len(raw))):
            header[key] = -len(packed)
            blobs.append(packed)
        else:
            header[key] = len(raw)
            blobs.append(raw)
    return b''.join((MAGIC, dumps([count, header]), b'\n', *blobs))


def build(rows, *, compress=True):
    return frame(encode(rows), compress=compress)


class IndexedTable(Table):
    """Lazy, cached reader over bytes or one entire seekable binary file.

    The caller owns any file handle and must keep it open during use.
    A projected read validates the directory and selected fields only.
    The bytes_read counter tracks bytes requested from the source, including
    framing and metadata. It does not measure OS-level physical reads.
    """

    def __init__(self, source, *, max_cells=None):
        self._source = source
        offset = len(MAGIC)
        if isinstance(source, bytes):
            if not source.startswith(MAGIC):
                raise ValueError('expected indexed frame')
            end = source.find(b'\n', offset)
            if end < 0:
                raise ValueError('missing index terminator')
            line = source[offset:end+1]
            total = len(source)
        else:
            source.seek(0, 2)
            total = source.tell()
            source.seek(0)
            if source.read(offset) != MAGIC:
                raise ValueError('expected indexed frame')
            line = source.readline()
            if not line.endswith(b'\n'):
                raise ValueError('missing index terminator')
        directory = loads(line)
        if type(directory) is not list or len(directory) != 2:
            raise ValueError('invalid directory')
        n, fields = directory
        if (type(n) is not int or n < 0 or type(fields) is not dict
                or (n == 0 and fields)):
            raise ValueError('invalid directory dimensions')
        if max_cells is not None and n*max(1, len(fields)) > max_cells:
            raise ValueError('cell limit exceeded')
        self.n = n
        self.bytes_read = pos = offset + len(line)
        self._index = {}
        self._cache = {}
        for name, size in fields.items():
            if type(size) is not int or not size:
                raise ValueError('invalid block length')
            self._index[name] = (pos, size)
            pos += abs(size)
        if pos != total:
            raise ValueError('directory does not cover exactly one frame')

    @property
    def columns(self):
        """Iteration exposes all names in original field order."""
        return self._index.keys()

    def __getitem__(self, name):
        if name in self._cache:
            return self._cache[name]
        pos, signed = self._index[name]
        length = abs(signed)
        if isinstance(self._source, bytes):
            data = self._source[pos:pos+length]
        else:
            self._source.seek(pos)
            data = self._source.read(length)
        self.bytes_read += len(data)
        if len(data) != length:
            raise ValueError('short column read')
        if signed < 0:
            data = inflate(data)
        column = Column(self.n, loads(data))
        self._cache[name] = column
        return column

    def check(self):
        """Force validation of every column, including unused ones."""
        for name in self.columns:
            self[name]
