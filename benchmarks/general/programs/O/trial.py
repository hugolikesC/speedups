"""Evaluate pointwise byte pipelines on ordered, independent records."""

from operator import add, xor
from random import Random


def label():
    return (
        "Cut a stencil on a grayscale poster",
        "Rate parcels by weight, distance and service",
        "Find hour-long room slots shared by two of three hosts",
        "Detect changed switches in short lighting console packets",
    )


def cases(seed):
    """Each job is a tuple of independent (operation, settings, columns) blocks."""
    draw = Random(seed).random

    def pick(stop):
        return int(draw() * stop)

    def samples(n, stop=256):
        return bytes(pick(stop) for _ in range(n))

    # A 64 by 48 "HI" stencil with partially covered edge pixels.
    n = 64 * 48
    paper, ink = bytes(192 + pick(64) for _ in range(n)), samples(n, 128)
    alpha = bytearray(n)
    width = 6 + pick(4)
    for y in range(5, 43):
        strokes = [(4, 30)] if 21 <= y < 21 + width else [(4, 4 + width), (30 - width, 30)]
        strokes.append((38, 60) if y < 5 + width or y >= 43 - width else (45, 45 + width))
        for left, right in strokes:
            start, stop = 64 * y + left, 64 * y + right
            alpha[start:stop] = b"\xff" * (stop - start)
            alpha[start], alpha[stop - 1] = pick(256), pick(256)
    poster = ("stencil", 72 + pick(112), (paper, ink, bytes(alpha)))

    # One manifest. Each row supplies weight units, route length and service ID.
    rates = (8 + pick(8), 3 + pick(6), 2 + pick(5), (0, 3 + pick(3), 8 + pick(5), 17 + pick(7)))
    parcels = ("rate", rates, (samples(2560), samples(2560), samples(2560, 4)))

    # 72 rooms over 28 days. A byte lists eight successive half-hour openings.
    def openings():
        return bytes(255 if pick(5) == 0 else pick(256) for _ in range(72 * 28))

    rooms = ("meeting", None, (openings(), openings(), openings(), openings()))

    # Periodic refreshes mostly repeat a bank. Include several bank sizes.
    packets = []
    for _ in range(96):
        before = samples((8, 16, 24, 32, 48, 64)[pick(6)])
        after = bytearray(before)
        if pick(6) == 0:
            after[pick(len(before))] ^= 1 << pick(8)
        packets.append(("switches", None, (before, bytes(after))))
    return {"first": (poster,), "second": (parcels,), "third": (rooms,), "adverse": tuple(packets)}


def _direct(kind, settings, columns):
    if kind == "stencil":
        return bytes([front if opacity >= settings else back
                      for back, front, opacity in zip(*columns)])
    if kind == "rate":
        base, step, zone, fees = settings
        return bytes([base + w // step + (d >> 5) * zone + fees[s]
                      for w, d, s in zip(*columns)])
    if kind == "meeting":
        starts = bytearray()
        for a, b, c, room in zip(*columns):
            a &= a >> 1
            b &= b >> 1
            c &= c >> 1
            room &= room >> 1
            starts.append(room & ((a & b) | (c & (a | b))))
        return bytes(starts)
    if kind == "switches":
        return bytes([x ^ y for x, y in zip(*columns)])
    raise ValueError(kind)


def direct(payload):
    return tuple(_direct(*block) for block in payload)


# Each function operates on one lane or many concatenated lanes.
def _select(back, front, mask):
    return back ^ ((front ^ back) & mask)


def _price(weight, distance, service):
    return weight + distance + service


def _quorum(a, b, c, room):
    return room & ((a & b) | (c & (a | b)))


def _prepare(kind, settings, columns):
    """Lower unary stages to byte lookups. Both column methods pay for these."""
    if kind == "stencil":
        back, front, opacity = columns
        mask = bytes(settings) + b"\xff" * (256 - settings)
        return _select, (back, front, opacity.translate(mask))
    if kind == "rate":
        base, step, zone, fees = settings
        w, d, s = columns
        weights = bytes(base + i // step for i in range(256))
        distance = b"".join(bytes([i * zone]) * 32 for i in range(8))
        service = bytes(fees).ljust(256, b"\x00")
        return _price, (w.translate(weights), d.translate(distance), s.translate(service))
    if kind == "meeting":
        # Compute consecutive openings before combining hosts. This prevents
        # mixing hosts across halves of a meeting or across adjacent days.
        pairs = bytes(i & (i >> 1) for i in range(256))
        return _quorum, tuple(col.translate(pairs) for col in columns)
    if kind == "switches":
        return xor, columns
    raise ValueError(kind)


def _paste(back, front, mask):
    """Copy long foreground runs with slices. Fuse selection for busy edges."""
    pos = mask.find(255)
    if pos < 0:
        return back
    if not pos and mask.find(0) < 0:
        return front
    if mask.count(b"\x00\xff") > len(mask) // 24:
        return bytes([f if m else b for b, f, m in zip(back, front, mask)])
    out = bytearray(back)
    while pos >= 0:
        end = mask.find(0, pos)
        if end < 0:
            out[pos:] = front[pos:]
            break
        out[pos:end] = front[pos:end]
        pos = mask.find(255, end)
    return bytes(out)


def _strong(kind, settings, columns):
    op, data = _prepare(kind, settings, columns)
    if op is _select:
        return _paste(*data)
    if op is _price:
        w, d, s = data
        return bytes(map(add, map(add, w, d), s))
    if op is _quorum:
        return bytes([r & ((a & b) | (c & (a | b))) for a, b, c, r in zip(*data)])
    a, b = data
    return bytes(len(a)) if a == b else bytes(map(xor, a, b))


def strong(payload):
    return tuple(_strong(*block) for block in payload)


def optimized(payload):
    """Use one byte per lane of a Python integer. Small blocks bypass packing."""
    answers = []
    for kind, settings, columns in payload:
        size = len(columns[0])
        if size < 32:
            answers.append(_strong(kind, settings, columns))
            continue
        op, data = _prepare(kind, settings, columns)
        words = [int.from_bytes(column, "little") for column in data]
        answers.append(op(*words).to_bytes(size, "little"))
    return tuple(answers)
