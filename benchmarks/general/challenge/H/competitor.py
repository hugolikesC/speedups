"""Byte projections from regular orders or transposed machine words."""

from itertools import compress, groupby, repeat
from operator import itemgetter
from struct import Struct


def _segments(fields, blocks):
    """Translate aligned blocks of offsets, joining each field in output order."""
    if not fields:
        return ()
    width = len(fields[0])
    streams = []
    for start, offsets in blocks:
        if not offsets:
            continue
        tables = fields
        if width > 256:
            tables = map(itemgetter(slice(start, start + 256)), tables)
        if start + 256 > width:
            tables = map(bytes.ljust, tables, repeat(256))
        streams.append(map(offsets.translate, tables))
    if not streams:
        return (b"",) * len(fields)
    if len(streams) == 1:
        return tuple(streams[0])
    return tuple(map(b"".join, zip(*streams)))


def _centres(width, size):
    """Low bytes of floor((2*i+1)*width/(2*size)), calculated together."""
    d = size * 2
    # Round the slope up with enough precision to preserve every floor.
    fraction = ((d * d - 1).bit_length() + 7) // 8
    scale = 1 << (8 * fraction)
    slope = (width * scale + d - 1) // d
    whole = max(1, ((width - 1).bit_length() + 7) // 8)
    stride = fraction + whole
    base = 1 << (8 * stride)
    # In big-endian digit order, (ones - size)/(base - 1) is 0,1,...,size-1.
    ones = int.from_bytes((b"\1" + bytes(stride - 1)) * size, "little")
    ramp = (ones - size) // (base - 1)
    scaled = (2 * ramp + ones) * slope
    return scaled.to_bytes(size * stride, "big")[whole - 1::stride]


def _resize(size, fields):
    if not size or not fields:
        return (b"",) * len(fields)
    width = len(fields[0])
    if not width:
        raise ValueError("cannot sample an empty row")
    if size < 16 or width > 16 * size:
        # A sparse resize might skip entire source blocks.
        order = tuple((2 * i + 1) * width // (2 * size) for i in range(size))
        return _project(order, fields)
    offsets = _centres(width, size)
    blocks = []
    first = 0
    for start in range(0, width, 256):
        # First output whose source index is at least start + 256.
        stop = min(size, (size * (start + 256) + (width - 1) // 2) // width)
        blocks.append((start, offsets[first:stop]))
        first = stop
    return _segments(fields, blocks)


def _calendar(spec, fields):
    weekday, closed = spec
    n = len(closed)
    flags = bytearray(closed).translate(b"\1" + bytes(255))
    for weekend in (5, 6):
        start = (weekend - weekday) % 7
        flags[start::7] = bytes(len(range(start, n, 7)))
    order = tuple(compress(range(n), flags))
    offsets = range(256)
    blocks = ((i, bytes(compress(offsets, flags[i:i + 256]))) for i in range(0, n, 256))
    return order, _segments(fields, blocks)


def _words(get, size, fields):
    """Gather one row of attributes with one integer subscript."""
    width = len(fields[0])
    result = []
    for start in range(0, len(fields), 8):
        batch = fields[start:start + 8]
        if len(batch) < 4:
            result.extend(map(bytes, map(get, batch)))
            continue
        stride, fmt = (4, "I") if len(batch) == 4 else (8, "Q")
        layout = Struct("@%d%s" % (size, fmt))
        if layout.size != size * stride:
            result.extend(map(bytes, map(get, batch)))
            continue
        interleaved = bytearray(width * stride)
        for lane, field in enumerate(batch):
            interleaved[lane::stride] = field
        # Cast and pack with the same native byte order. Zero-filled unused
        # lanes are never read out. The tuple contains one word per request.
        words = memoryview(interleaved).cast(fmt)
        selected = layout.pack(*get(words))
        result.extend(selected[i::stride] for i in range(len(batch)))
    return tuple(result)


def _runs(order):
    """Attempt aligned runs, allowing short outliers among longer groups."""
    n = len(order)
    if n < 64:
        return None
    mid = n // 2
    page = order[mid] >> 8
    if order[mid - 1] >> 8 != page or order[mid + 1] >> 8 != page:
        return None
    packed = Struct("<%dH" % n).pack(*order)
    offsets = packed[::2]
    limit = max(2, n // 64)
    blocks = []
    start = 0
    for page, group in groupby(packed[1::2]):
        if len(blocks) == limit:
            return None
        stop = start + len(bytes(group))
        blocks.append((page << 8, offsets[start:stop]))
        start = stop
    return blocks


def _project(order, fields):
    if not fields:
        return ()
    if not order:
        return (b"",) * len(fields)
    if len(order) == 1:
        pos = order[0]
        return tuple(field[pos:pos + 1] for field in fields)
    width = len(fields[0])
    if width <= 256:
        return _segments(fields, ((0, bytes(order)),))
    if width <= 65536 and len(fields) >= 4:
        blocks = _runs(order)
        if blocks:
            return _segments(fields, blocks)
    get = itemgetter(*order)
    if len(fields) < 4 or 4 * len(order) < width:
        return tuple(map(bytes, map(get, fields)))
    return _words(get, len(order), fields)


def competitor(payload):
    """Return complete ordered answers for a valid projection payload."""
    kind, spec, fields = payload
    if kind == "resize":
        return _resize(spec, fields)
    if kind == "finish":
        order = tuple(sorted(range(len(spec)), key=spec.__getitem__))
        times = itemgetter(*order)(spec) if len(order) >= 2 else tuple(spec)
        return order, times, _project(order, fields)
    if kind == "calendar":
        return _calendar(spec, fields)
    if kind == "picklist":
        return _project(spec, fields)
    raise ValueError("unknown operation")
