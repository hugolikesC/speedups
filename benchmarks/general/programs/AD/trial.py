"""Byte-range selection on packed records, with whole-run consumers."""

from array import array
from itertools import compress
from random import Random


def label():
    return (
        "Clear faint pixels around a packed RGBA sprite",
        "Extract order lines for a warehouse picking zone",
        "Report high-load machine cycles and their total energy",
        "Clear faint pixels in a dithered RGBA texture",
    )


def _cycles(data, spans):
    return tuple((a, b, sum(data[2*a + 1:2*b:2])) for a, b in spans)


def _intervals(load, low, high):
    start = None
    for i, value in enumerate(load):
        if low <= value <= high:
            if start is None:
                start = i
        elif start is not None:
            yield start, i
            start = None
    if start is not None:
        yield start, len(load)


def direct(payload):
    op, data, low, high = payload
    if op == "clear":
        result = bytearray(data)
        pixels = memoryview(result).cast("I")
        for i, alpha in enumerate(data[3::4]):
            if low <= alpha <= high:
                pixels[i] = 0
        return bytes(result)
    if op == "orders":
        return b"".join(data[p:p + 8] for p in range(0, len(data), 8)
                        if low <= data[p + 4] <= high)
    if op == "cycles":
        return _cycles(data, _intervals(data[::2], low, high))
    raise ValueError(op)


def _flags(op, data, low, high):
    if op == "clear":
        column = data[3::4]
    elif op == "orders":
        column = data[4::8]
    elif op == "cycles":
        column = data[::2]
    else:
        raise ValueError(op)
    table = bytes(low) + b"\x01" * (high - low + 1) + bytes(255 - high)
    return column.translate(table)


def _group(indices):
    first = next(indices, None)
    if first is None:
        return
    stop = first + 1
    for i in indices:
        if i != stop:
            yield first, stop
            first = i
        stop = i + 1
    yield first, stop


def _individual(op, data, flags):
    if op == "orders":
        words = memoryview(data).cast("Q")
        return array("Q", compress(words, flags)).tobytes()
    selected = compress(range(len(flags)), flags)
    if op == "clear":
        result = bytearray(data)
        pixels = memoryview(result).cast("I")
        for i in selected:
            pixels[i] = 0
        return bytes(result)
    return _cycles(data, _group(selected))


def strong(payload):
    op, data, low, high = payload
    return _individual(op, data, _flags(op, data, low, high))


def _runs(flags):
    start = flags.find(b"\x01")
    while start >= 0:
        stop = flags.find(b"\x00", start + 1)
        if stop < 0:
            yield start, len(flags)
            return
        yield start, stop
        start = flags.find(b"\x01", stop + 1)


def optimized(payload):
    op, data, low, high = payload
    flags = _flags(op, data, low, high)
    # Isolated hits can cost more searches and slices than individual visits.
    runs = flags.startswith(b"\x01") + flags.count(b"\x00\x01")
    if 32 * runs > len(flags):
        return _individual(op, data, flags)

    spans = _runs(flags)
    if op == "orders":
        return b"".join(data[8*a:8*b] for a, b in spans)
    if op == "clear":
        result = bytearray(data)
        view = memoryview(result)
        for a, b in spans:
            view[4*a:4*b] = bytes(4 * (b - a))
        return bytes(result)
    return _cycles(data, spans)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def blob(n):
        return b"".join(draw(1 << 48).to_bytes(6, "little")
                        for _ in range((n + 5) // 6))[:n]

    # A solid-centered sprite with translucent outer pixels and uneven edges.
    width, height = 160, 96
    sprite = bytearray(blob(width * height * 4))
    for y in range(height):
        margin = 10 + abs(height // 2 - y) + draw(5)
        faint = bytes([draw(16)]) * margin
        center = bytes([200 + draw(56)]) * (width - 2 * margin)
        sprite[4*y*width + 3:4*(y + 1)*width:4] = faint + center + faint
    first = ("clear", bytes(sprite), 0, 16 + draw(16))

    # Picking waves are grouped by aisle. The five low bits identify the bin.
    orders = bytearray()
    for _ in range(112):
        aisle = 32 * draw(8)
        batch = bytearray(blob(8 * (64 + draw(96))))
        batch[4::8] = bytes(aisle + (v & 31) for v in batch[4::8])
        orders.extend(batch)
    zone = 32 * draw(7)
    second = ("orders", bytes(orders), zone, zone + 63)

    # Idle, ramp up, hold, ramp down. The second byte records energy per tick.
    trace = bytearray()
    for _ in range(42):
        peak = 168 + draw(88)
        load = (bytes(48 + draw(96)) + bytes(range(0, peak, 2))
                + bytes([peak]) * (24 + draw(80)) + bytes(range(peak, -1, -2)))
        block = bytearray(2 * len(load))
        block[::2] = load
        block[1::2] = blob(len(load))
        trace.extend(block)
    third = ("cycles", bytes(trace), 185 + draw(20), 255)

    # Independent alpha noise breaks up the selected pixels.
    adverse = ("clear", blob(width * height * 4), 0, 106 + draw(44))
    return {"first": first, "second": second, "third": third, "adverse": adverse}
