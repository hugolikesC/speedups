"""Factor a byte projection through reusable local indices."""
from collections import defaultdict
from itertools import compress, count, repeat
from math import gcd
from operator import itemgetter, sub
from struct import Struct


def _one(offsets, fields):
    if len(fields[0]) < 256:
        fields = map(bytes.ljust, fields, repeat(256))
    return tuple(map(offsets.translate, fields))


def _emit(fields, parts):
    """Each pair names a source window and its output's local indices."""
    width = len(fields[0])
    streams = []
    for start, offsets in parts:
        if not offsets:
            continue
        if start + 256 > width:
            # Shift the *indices* once so every source table is full length.
            move = start + 256 - width
            offsets = offsets.translate(bytes(range(move, 256)).ljust(256))
            start = width - 256
        rows = map(itemgetter(slice(start, start + 256)), fields)
        streams.append(map(offsets.translate, rows))
    if not streams:
        return (b"",) * len(fields)
    if len(streams) == 1:
        return tuple(streams[0])
    return tuple(map(b"".join, zip(*streams)))


def _basis(order, fields):
    """Make an arbitrary set of up to 256 positions into a lookup table."""
    # Only new positions consume a rank. The first rank outside byte range
    # stops the conversion without building a dictionary of the full order.
    keys = defaultdict(count().__next__)
    try:
        codes = bytes(map(keys.__getitem__, order))
    except ValueError:
        return None
    if len(keys) == 1:
        pos = order[0]
        return tuple(row[pos:pos + 1] * len(order) for row in fields)
    read = itemgetter(*keys)
    tables = map(bytes, map(read, fields))
    if len(keys) < 256:
        tables = map(bytes.ljust, tables, repeat(256))
    return tuple(map(codes.translate, tables))


def _local(order, width):
    # Cover consecutive requests by arbitrary 256-wide windows. A few
    # isolated jumps are allowed even when their own windows are tiny.
    budget = max(2, len(order) // 48)
    low = high = order[0]
    start = 0
    runs = []
    for i, pos in enumerate(order):
        if pos < high - 255 or pos > low + 255:
            if len(runs) >= budget - 1:
                return None
            runs.append((start, i, min(low, width - 256)))
            low = high = pos
            start = i
        elif pos < low:
            low = pos
        elif pos > high:
            high = pos
    runs.append((start, len(order), min(low, width - 256)))
    return [(base, bytes(map(sub, order[a:b], repeat(base)))) for a, b, base in runs]


def _scattered(order, fields):
    # Use the transposed-word technique only on dense projections.
    get = itemgetter(*order)
    n = len(order)
    width = len(fields[0])
    if len(fields) < 4 or 4 * n < width:
        return tuple(map(bytes, map(get, fields)))
    result = []
    for first in range(0, len(fields), 8):
        batch = fields[first:first + 8]
        lanes, code = (4, "I") if len(batch) == 4 else (8, "Q")
        pack = Struct(f"@{n}{code}")
        if len(batch) < 4 or pack.size != lanes * n:
            result.extend(map(bytes, map(get, batch)))
            continue
        data = bytearray(lanes * width)
        for i, row in enumerate(batch):
            data[i::lanes] = row
        if n >= 2 * width:
            # Box each word once when there are many more reads than rows.
            rows = Struct(f"@{width}{code}").unpack(data)
        else:
            rows = memoryview(data).cast(code)
        selected = pack.pack(*get(rows))
        result.extend(selected[i::lanes] for i in range(len(batch)))
    return tuple(result)


def _project(order, fields, permutation=False):
    if not fields:
        return ()
    n = len(order)
    if not n:
        return (b"",) * len(fields)
    if n == 1:
        pos = order[0]
        return tuple(row[pos:pos + 1] for row in fields)
    width = len(fields[0])
    first = order[0]
    step = order[1] - first
    if step and order[-1] == first + (n - 1) * step:
        stop = first + n * step
        if order == tuple(range(first, stop, step)):
            if step == 1 and n == width:
                return fields
            take = itemgetter(slice(first, None if stop < 0 else stop, step))
            return tuple(map(take, fields))
    if width <= 256:
        return _one(bytes(order), fields)

    if n >= 48:
        # Samples only decide whether a full validation is worth attempting.
        mid = n // 2
        pivot = order[mid]
        if abs(pivot - order[mid - 1]) < 256 and abs(pivot - order[mid + 1]) < 256:
            parts = _local(order, width)
            if parts:
                return _emit(fields, parts)
        if not permutation:
            sample = order[:512]
            if 2 * len(set(sample)) <= len(sample):
                answer = _basis(order, fields)
                if answer is not None:
                    return answer
    return _scattered(order, fields)


def _centres(width, size, count):
    """One base-B division computes the low index bytes of a centre map."""
    den = 2 * size
    factor = gcd(width, den)
    num, den = width // factor, den // factor
    fraction = ((2 * count * den - 1).bit_length() + 7) // 8
    scale = 1 << (8 * fraction)
    slope = (num * scale + den - 1) // den
    last = (2 * count - 1) * slope
    stride = max(fraction + 1, ((last + 1).bit_length() + 7) // 8)
    base = 1 << (8 * stride)
    first = slope.to_bytes(stride, "big")
    delta = (2 * slope).to_bytes(stride, "big") if count > 1 else b""
    raw = first + delta * (count - 1) + bytes(stride)
    packed = int.from_bytes(raw, "big") // (base - 1)
    return packed.to_bytes(count * stride, "big")[stride - fraction - 1::stride]


def _resize(size, fields):
    if not fields or not size:
        return (b"",) * len(fields)
    width = len(fields[0])
    if not width:
        raise ValueError("cannot sample an empty row")
    if width == size:
        return fields
    if width % size == 0:
        step = width // size
        return tuple(map(itemgetter(slice(step // 2, None, step)), fields))
    if width == 1:
        return tuple(row * size for row in fields)
    if size < 16 or width > 16 * size:
        visit = range(width, width + 2 * width * size, 2 * width)
        return _project(tuple(i // (2 * size) for i in visit), fields)

    if width <= 256:
        return _one(_centres(width, size, size), fields)
    # After 'period' outputs the source moves by exactly 'pages' tables.
    unit = gcd(256 * size, width)
    period, pages = 256 * size // unit, width // unit
    codes = _centres(width, size, min(period, size))
    parts = []
    first = 0
    for i, start in enumerate(range(0, width, 256)):
        stop = min(size, (size * (start + 256) + (width - 1) // 2) // width)
        if i < pages:
            offsets = codes[first:stop]
        else:
            offsets = parts[i % pages][1][:stop - first]
        parts.append((start, offsets))
        first = stop
    return _emit(fields, parts)


def _calendar(spec, fields):
    weekday, closed = spec
    n = len(closed)
    if type(closed) is bytes:
        flags = bytearray(closed).translate(b"\1" + bytes(255))
    else:
        flags = bytearray(not flag for flag in closed)
    for weekend in (5, 6):
        start = (weekend - weekday) % 7
        flags[start::7] = bytes(len(range(start, n, 7)))
    order = tuple(compress(range(n), flags))
    if not fields or not order:
        return order, (b"",) * len(fields)
    if n != len(fields[0]):
        return order, _project(order, fields)
    if n <= 256:
        return order, _one(bytes(order), fields)
    if 16 * len(order) < n:
        return order, _project(order, fields)
    offsets = bytes(range(256))
    parts = ((i, bytes(compress(offsets, flags[i:i + 256]))) for i in range(0, n, 256))
    return order, _emit(fields, parts)


def improved(payload):
    kind, spec, fields = payload
    if kind == "resize":
        return _resize(spec, fields)
    if kind == "calendar":
        return _calendar(spec, fields)
    if kind == "finish":
        order = tuple(sorted(range(len(spec)), key=spec.__getitem__))
        times = itemgetter(*order)(spec) if len(order) > 1 else tuple(spec)
        return order, times, _project(order, fields, permutation=True)
    if kind == "picklist":
        return _project(spec, fields)
    raise ValueError("unknown operation")
