"""Project immutable records using verified affine spans and shared results."""

from operator import itemgetter
from struct import Struct


def _sources(sources, read):
    # The input tuple keeps every source alive until all lookups are done.
    if len(sources) == 1:
        return (read(sources[0]),)
    results = {}
    out = []
    for source in sources:
        key = id(source)
        value = results.get(key)
        if value is None:
            value = results[key] = read(source)
        out.append(value)
    return tuple(out)


def _streams(width, count, data):
    if count == 1:
        return (data,)
    if not data:
        return (b"",) * count
    if width == 1:
        return tuple(data[i::count] for i in range(count))
    if len(data) == count * width:
        return tuple(data[i:i + width] for i in range(0, len(data), width))
    rows = memoryview(data).cast("B", (len(data) // width, width))
    return tuple(rows[i::count].tobytes() for i in range(count))


def _glyphs(width, height, cols, ids, data):
    if not ids or not height:
        return (b"",) * len(ids)
    span = height * cols
    skip = span - cols
    # One request per distinct tile, even when the atlas itself is very sparse.
    tiles = dict.fromkeys(ids)
    if height == 1 or cols == 1:
        size = height * width
        for i in tiles:
            tiles[i] = data[i * size:i * size + size]
    elif width == 1:
        for i in tiles:
            start = i + i // cols * skip
            tiles[i] = data[start:start + span:cols]
    else:
        count = len(data) // width
        rows = memoryview(data)[:count * width].cast("B", (count, width))
        for i in tiles:
            start = i + i // cols * skip
            tiles[i] = rows[start:start + span:cols].tobytes()
    # Dict order is first-use order. No second lookup pass for unique requests.
    if len(tiles) == len(ids):
        return tuple(tiles.values())
    return tuple(map(tiles.__getitem__, ids))


def _rings(width, pivot, banks):
    if not banks or not banks[0]:
        return (b"",) * len(banks)
    count = len(banks[0]) // width
    whole = pivot == 0 or pivot == count
    edge = pivot - 1
    if width == 1:
        if whole:
            return _sources(banks, lambda b: b[::-1])
        return _sources(banks, lambda b: b[edge::-1] + b[:edge:-1])
    shape = (count, width)
    first = slice(None if whole else edge, None, -1)
    second = slice(None, edge, -1)

    def read(data):
        rows = memoryview(data).cast("B", shape)
        prefix = rows[first].tobytes()
        return prefix if whole else prefix + rows[second].tobytes()

    return _sources(banks, read)


def _step(ids, lo, hi):
    # Cheap rejection before constructing a bounded exact comparison tuple.
    if hi - lo < 2:
        return 0
    start = ids[lo]
    step = ids[lo + 1] - start
    if ids[hi - 1] != start + step * (hi - lo - 1):
        return None
    if step:
        expected = tuple(range(start, start + step * (hi - lo), step))
    else:
        expected = (start,) * (hi - lo)
    return step if ids[lo:hi] == expected else None


def _runs(ids, width, pitch):
    """Verify coarse windows, then refine only failed ones. Gaps are literal."""
    spans = []
    n = len(ids)

    def keep(lo, hi, step):
        if step is None or step * pitch % width:
            return
        if spans and spans[-1][1] == lo:
            a, _, old = spans[-1]
            if (old == step or hi - lo == 1) and ids[lo] - ids[lo - 1] == old:
                spans[-1] = (a, hi, old)
                return
        if hi - lo >= 4 or hi - lo == n:
            spans.append((lo, hi, step))

    for start in range(0, n, 256):
        stop = min(start + 256, n)
        d = _step(ids, start, stop)
        if d is not None:
            keep(start, stop, d)
        elif stop - start > 16:
            for lo in range(start, stop, 16):
                hi = min(lo + 16, stop)
                keep(lo, hi, _step(ids, lo, hi))

    # A failed window may hide a long usable prefix or suffix. Grow only into
    # gaps. Ownership passes left to right, so no field is emitted twice.
    left = 0
    for i, (a, b, d) in enumerate(spans):
        right = spans[i + 1][0] if i + 1 < len(spans) else n
        while a > left and ids[a] - ids[a - 1] == d:
            a -= 1
        while b < right and ids[b] - ids[b - 1] == d:
            b += 1
        spans[i] = (a, b, d)
        left = b
    return spans


def _literal(ids, width, pitch):
    """Read a wholly irregular request using a dense table or explicit slices."""
    count = max(ids) + 1
    if pitch >= width and count <= 2 * len(ids):
        field = f"{width}s"
        gap = f"{pitch - width}x" if pitch > width else ""
        unpack = Struct("=" + (field + gap) * (count - 1) + field).unpack_from
        take = itemgetter(*ids)
        return lambda data: b"".join(take(unpack(data)))
    positions = tuple(i * pitch for i in ids)
    return lambda data: b"".join([data[p:p + width] for p in positions])


def _take(start, stride, count):
    stop = start + count * stride
    return slice(start, stop if stop >= 0 else None, stride)


def _piece(start, stride, count, width):
    if stride == 0:
        field = slice(start, start + width)
        return lambda data: data[field] * count
    if stride == width:
        return itemgetter(slice(start, start + count * width))
    row, offset = divmod(start, width)
    take = _take(row, stride // width, count)
    if width == 1:
        return itemgetter(take)

    def read(data):
        size = (len(data) - offset) // width
        rows = memoryview(data)[offset:offset + size * width].cast("B", (size, width))
        return rows[take].tobytes()

    return read


def _plan(ids, width, pitch, spans):
    # Assemble once. Contiguous intervals can stay views until the join.
    ops = []
    need_rows = False
    packed = all(d * pitch == width for _, _, d in spans)

    def gap(a, b):
        if b - a == 1 or (packed and b - a <= 16):
            for i in range(a, b):
                pos = ids[i] * pitch
                ops.append(("view", slice(pos, pos + width)))
        elif b > a:
            take = itemgetter(*(slice(i * pitch, i * pitch + width) for i in ids[a:b]))
            ops.append(("fields", take))

    cursor = 0
    for lo, hi, step in spans:
        gap(cursor, lo)
        start, stride = ids[lo] * pitch, step * pitch
        if stride == width:
            ops.append(("view", slice(start, start + (hi - lo) * width)))
        elif width > 1 and start % width == 0 and stride:
            need_rows = True
            ops.append(("rows", _take(start // width, stride // width, hi - lo)))
        else:
            ops.append(("piece", _piece(start, stride, hi - lo, width)))
        cursor = hi
    gap(cursor, len(ids))
    if all(kind == "view" for kind, _ in ops):
        # A mixed plan always has at least two pieces. The getter returns a
        # tuple of contiguous views, so no intermediate payload bytes are needed.
        take = itemgetter(*(arg for _, arg in ops))
        return lambda data: b"".join(take(memoryview(data)))

    def read(data):
        raw = memoryview(data)
        if need_rows:
            count = len(data) // width
            table = raw[:count * width].cast("B", (count, width))
        chunks = []
        for kind, arg in ops:
            if kind == "rows":
                chunks.append(table[arg].tobytes())
            elif kind == "view":
                chunks.append(raw[arg])
            elif kind == "fields":
                chunks.extend(arg(data))
            else:
                chunks.append(arg(data))
        return b"".join(chunks)

    return read


def _repair(ids, width, pitch, spans, frames):
    """Try a shared stride across fragmented runs, verifying only their gaps."""
    lo, _, step = spans[0]
    stride = step * pitch
    if not step or stride == width or pitch % width:
        return None
    first = ids[lo] - lo * step
    last = first + (len(ids) - 1) * step
    if min(first, last) < 0:
        return None
    if any(d != step or ids[a] != first + a * step for a, _, d in spans):
        return None
    required = max(first, last) * pitch + width
    if any(len(frame) < required for frame in frames):
        return None

    patches = []
    limit = len(ids) // 32
    cursor = 0
    for a, b, _ in spans + [(len(ids), len(ids), 0)]:
        for i in range(cursor, a):
            if ids[i] != first + i * step:
                if len(patches) >= limit:
                    return None
                src = ids[i] * pitch
                patches.append((slice(i * width, (i + 1) * width), slice(src, src + width)))
        cursor = b
    take = _take(first * pitch // width, stride // width, len(ids))

    def read(data):
        count = len(data) // width
        rows = memoryview(data)[:count * width].cast("B", (count, width))
        packed = bytearray(rows[take])
        for dest, src in patches:
            packed[dest] = data[src]
        return bytes(packed)

    return read


def _mesh(width, pitch, ids, frames):
    n = len(ids)
    if not frames or not n:
        return (b"",) * len(frames)
    if not pitch or n == 1:
        return _sources(frames, _piece(ids[0] * pitch, 0, n, width))
    spans = _runs(ids, width, pitch)
    if not spans:
        read = _literal(ids, width, pitch)
    elif len(spans) == 1 and spans[0][:2] == (0, n):
        read = _piece(ids[0] * pitch, spans[0][2] * pitch, n, width)
    else:
        # Keep a single break as pieces. Many separate strided gathers can
        # instead share a verified base progression and a few replacements.
        read = _repair(ids, width, pitch, spans, frames) if len(spans) > 2 else None
        if read is None:
            read = _plan(ids, width, pitch, spans)
    return _sources(frames, read)


def improved(payload):
    kind = payload[0]
    if kind == "streams":
        return _streams(*payload[1:])
    if kind == "glyphs":
        return _glyphs(*payload[1:])
    if kind == "rings":
        return _rings(*payload[1:])
    if kind == "mesh":
        return _mesh(*payload[1:])
    raise ValueError("unknown layout")
