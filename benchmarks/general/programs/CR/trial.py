"""Gather ordered fixed-width byte records, with a strided buffer fast path."""

from operator import itemgetter
from random import Random
from struct import Struct


def label():
    return ("Split multiplexed motion measurements into station streams",
            "Extract packed glyph bitmaps from a font atlas in requested order",
            "Export synchronized circular event histories newest first",
            "Expand indexed triangle positions with a reordered mesh boundary")


def cases(seed):
    draw = Random(seed).random

    def raw(n):
        return bytes(int(draw() * 256) for _ in range(n))

    # Each instrument contributes three 32-bit coordinates to a time step.
    stations = 5 + int(draw() * 4)
    ticks = 768 + int(draw() * 193)
    streams = ("streams", 12, stations, raw(stations * ticks * 12))

    # Monochrome glyphs, row-aligned to whole bytes. The order is a font subset.
    row = 9 + int(draw() * 4)
    height = 80 + int(draw() * 33)
    cols = 8
    ids = list(range(cols * 8))
    for i in range(len(ids) - 1, 0, -1):
        j = int(draw() * (i + 1))
        ids[i], ids[j] = ids[j], ids[i]
    glyphs = ("glyphs", row, height, cols, tuple(ids[:56]), raw(row * height * len(ids)))

    # The next write slot is shared by the full rings.
    slots = 768 + int(draw() * 257)
    pivot = int(draw() * slots)
    rings = ("rings", 16, pivot, tuple(raw(slots * 16) for _ in range(4)))

    # A short seam near the end changes the winding of a strip of triangles.
    faces = 352 + int(draw() * 65)
    seam = faces - 8 - int(draw() * 25)
    order = tuple(3 * face + k for face in range(faces)
                  for k in ((0, 2, 1) if seam <= face < seam + 6 else (0, 1, 2)))
    mesh = ("mesh", 12, 24, order, tuple(raw(24 * 3 * faces) for _ in range(3)))
    return {"first": streams, "second": glyphs, "third": rings, "adverse": mesh}


def _run(payload, compile_read):
    tag, *args = payload
    if tag == "streams":
        width, n, data = args
        pitch = n * width
        read = compile_read(width, range(0, len(data), pitch))
        return tuple(read(data, i) for i in range(0, pitch, width))
    if tag == "glyphs":
        width, height, cols, ids, data = args
        pitch = cols * width
        read = compile_read(width, range(0, height * pitch, pitch))
        return tuple(read(data, i // cols * height * pitch + i % cols * width)
                     for i in ids)
    if tag == "rings":
        width, pivot, banks = args
        if not banks:
            return ()
        cut = pivot * width
        head = compile_read(width, range(cut - width, -width, -width))
        tail = compile_read(width, range(len(banks[0]) - width, cut - width, -width))
        return tuple(head(data) + tail(data) for data in banks)
    if tag == "mesh":
        width, pitch, ids, frames = args
        read = compile_read(width, tuple(i * pitch for i in ids))
        return tuple(read(data) for data in frames)
    raise ValueError("unknown job")


def _plain(width, starts):
    def read(data, base=0):
        positions = starts
        if base:  # Only range jobs translate their positions.
            positions = range(starts.start + base, starts.stop + base, starts.step)
        return b"".join([data[i:i + width] for i in positions])
    return read


def _compiled(width, starts):
    n = len(starts)
    if not n:
        return lambda data, base=0: b""
    first = starts[0]
    if n == 1:
        return lambda data, base=0: data[base + first:base + first + width]
    if not isinstance(starts, range):
        pick = itemgetter(*(slice(i, i + width) for i in starts))
        return lambda data: b"".join(pick(data))

    step = starts.step
    if step == width:
        return lambda data, base=0: data[base + first:base + first + width * n]
    if width == 1:
        def lane(data, base=0):
            stop = base + first + n * step
            return data[base + first:stop if stop >= 0 else None:step]
        return lane
    gap = abs(step) - width
    if gap < 0:
        return _plain(width, starts)
    field = f"{width}s"
    skip = f"{gap}x" if gap else ""
    unpack = Struct("=" + (field + skip) * (n - 1) + field).unpack_from
    if step < 0:
        low = starts[-1]
        return lambda data, base=0: b"".join(unpack(data, low + base)[::-1])
    return lambda data, base=0: b"".join(unpack(data, first + base))


def _bulk(width, starts, reuse_shape=True):
    n = len(starts)
    if n < 4:
        return _compiled(width, starts)
    if not isinstance(starts, range):
        first = starts[0]
        step = starts[1] - first
        if starts[-1] != first + step * (n - 1):
            return _compiled(width, starts)
        for i in range(2, n):
            if starts[i] - starts[i - 1] != step:
                return _compiled(width, starts)
        if not step:
            return lambda data: data[first:first + width] * n
        starts = range(first, first + n * step, step)

    if width == 1 or starts.step == width or starts.step % width:
        return _compiled(width, starts)

    first = starts[0]
    stride = starts.step // width
    distance = n * stride
    # Reuse one reshape within this job while the source and alignment agree.
    last = origin = rows = None

    def read(data, base=0):
        nonlocal last, origin, rows
        index, offset = divmod(first + base, width)
        if data is last and offset == origin:
            table = rows
        else:
            count = (len(data) - offset) // width
            table = memoryview(data)[offset:offset + count * width].cast("B", (count, width))
            if reuse_shape:
                last, origin, rows = data, offset, table
        end = index + distance
        return table[index:end if end >= 0 else None:stride].tobytes()
    return read


def prepare(spans):
    """Also accept arbitrary ordered half-open intervals without holding a source."""
    runs = []
    for start, stop in spans:
        if start == stop:
            continue
        if runs and runs[-1][1] == start:
            runs[-1] = (runs[-1][0], stop)
        else:
            runs.append((start, stop))
    if not runs:
        return lambda data: b""
    width = runs[0][1] - runs[0][0]
    if all(b - a == width for a, b in runs):
        return _bulk(width, tuple(a for a, b in runs), reuse_shape=False)
    pick = itemgetter(*(slice(a, b) for a, b in runs))
    return lambda data: b"".join(pick(data))


def direct(payload):
    return _run(payload, _plain)


def strong(payload):
    return _run(payload, _compiled)


def optimized(payload):
    return _run(payload, _bulk)
