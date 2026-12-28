"""Refresh many fixed linear mixtures when a few source records change."""

from itertools import repeat
from operator import add, mul, sub
from random import Random
from struct import Struct


def label():
    return (
        "Blend live lighting colors across a thumbnail",
        "Recalculate assembly weights after component substitutions",
        "Flag log windows containing enough events from enabled categories",
        "Reclassify a short log with a large, frequently replaced category list",
    )


def _tint(rgb):
    r, g, b = rgb
    return r | (g << 16) | (b << 32)


def _grams(record):
    gross, tare, units = record
    return (gross - tare + units - 1) // units


def _enabled(record):
    severity, muted = record
    return int(severity >= 3 and not muted)


# Width in bytes per packed position. Each color channel has 16 bits.
_SPECS = {"light": (_tint, 6), "kit": (_grams, 4), "log": (_enabled, 1)}
_FLAGS = b"\0" * 8 + b"\1" * 248


def _light_planes(block, stride=6):
    # Each channel has 8 fractional bits. Keep the integer bytes.
    return block[1::stride], block[3::stride], block[5::stride]


def _raw_totals(kind, rows, values):
    if kind == "log":
        table = bytes(values).ljust(256, b"\0")
        return bytes(row.translate(table).count(1) for row in rows)
    return tuple(sum(map(mul, row, values)) for row in rows)


def _formatter(kind, size):
    if kind == "kit":
        return tuple
    if kind == "light":
        pack = Struct("<%dQ" % size).pack
        return lambda v: _light_planes(pack(*v), 8)
    return lambda v: v.translate(_FLAGS)


def direct(payload):
    """Recompute complete mixtures after each batch with native primitives."""
    kind, rows, records, batches = payload
    decode, _ = _SPECS[kind]
    values = list(map(decode, records))
    if kind == "log":
        table = bytearray(256)
        table[:len(values)] = bytes(values)

        def render():
            return bytes(row.translate(table).count(1) >= 8 for row in rows)
        values = table
    else:
        emit = _formatter(kind, len(rows))

        def render():
            return emit(_raw_totals(kind, rows, values))

    out = [render()]
    for batch in batches:
        for key, record in batch:
            values[key] = decode(record)
        out.append(render() if batch else out[-1])
    return tuple(out)


def strong(payload):
    """Update a vector of totals with a lazy transposed index and built-in map."""
    kind, rows, records, batches = payload
    if kind == "log" and max(map(len, rows), default=0) > 255:
        return direct(payload)
    decode, _ = _SPECS[kind]
    values = list(map(decode, records))
    count = len(values)
    emit = _formatter(kind, len(rows))
    totals = _raw_totals(kind, rows, values)
    out = [emit(totals)]
    collect = bytes if kind == "log" else tuple
    columns = [None] * count
    flat = None if kind == "log" else b"".join(rows)
    for batch in batches:
        prior = totals
        if len(batch) * 2 >= count and batch:
            # Wholesale replacements can be cheaper as a fresh dot product.
            for key, record in batch:
                values[key] = decode(record)
            totals = _raw_totals(kind, rows, values)
        else:
            for key, record in batch:
                new = decode(record)
                diff = new - values[key]
                if not diff:
                    continue
                values[key] = new
                col = columns[key]
                if col is None:
                    col = (tuple(map(bytes.count, rows, repeat(key))) if flat is None
                           else flat[key::count])
                    columns[key] = col
                if diff == 1:
                    totals = collect(map(add, totals, col))
                elif diff == -1:
                    totals = collect(map(sub, totals, col))
                else:
                    totals = collect(map(add, totals, map(mul, col, repeat(diff))))
        out.append(out[-1] if prior is totals else emit(totals))
    return tuple(out)


def _coefficients(kind, rows, count, width):
    """Pack one column per source. No matrix index is supplied by the caller."""
    flat = None if kind == "log" else b"".join(rows)
    padded = bytearray(len(rows) * width) if width > 1 else None
    columns = []
    for key in range(count):
        if flat is None:
            col = bytes(map(bytes.count, rows, repeat(key)))
        else:
            col = flat[key::count]
        if padded is not None:
            padded[::width] = col
            col = padded
        columns.append(int.from_bytes(col, "little"))
    return columns


def _packed(payload):
    """Pack bounded totals into separate digits of a single integer."""
    kind, rows, records, batches = payload
    decode, width = _SPECS[kind]
    values = list(map(decode, records))
    size = len(rows) * width
    columns = _coefficients(kind, rows, len(values), width)
    total = sum(map(mul, columns, values))
    if kind == "log":
        emit = lambda block: block.translate(_FLAGS)
    elif kind == "light":
        emit = _light_planes
    else:
        emit = Struct("<%dI" % len(rows)).unpack

    out = [emit(total.to_bytes(size, "little"))]
    for batch in batches:
        prior = total
        for key, record in batch:
            new = decode(record)
            diff = new - values[key]
            if diff:
                values[key] = new
                if diff == 1:
                    total += columns[key]
                elif diff == -1:
                    total -= columns[key]
                else:
                    total += columns[key] * diff
        out.append(out[-1] if total == prior else emit(total.to_bytes(size, "little")))
    return tuple(out)


def optimized(payload):
    """Decline eager transposition on short, wide jobs or oversized windows."""
    kind, rows, records, _ = payload
    if len(rows) < len(records):
        return strong(payload)
    if kind == "log" and max(map(len, rows), default=0) > 255:
        return direct(payload)
    return _packed(payload)


def cases(seed):
    """Synthetic raw records and ordered edits. All indices are zero-based."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def tint():
        return bytes((pick(256), pick(256), pick(256)))

    def layer_weights():
        # A pixel receives 256 shares of illumination across 12 lamps.
        cuts = [0, *sorted(1 + pick(255) for _ in range(11)), 256]
        return bytes(b - a for a, b in zip(cuts, cuts[1:]))

    pixels = tuple(layer_weights() for _ in range(144))
    lamps = tuple(tint() for _ in range(12))
    lighting = []
    for t in range(32):
        start = pick(12)
        lighting.append(tuple(((start + j) % 12, tint()) for j in range(1 + t % 2)))

    def pack():
        units = 1 + pick(16)
        tare = 10 + pick(80)
        return tare + units * (5 + pick(1800)) + pick(units), tare, units

    kits = tuple(bytes(pick(9) if pick(4) else 0 for _ in range(18)) for _ in range(160))
    parts = tuple(pack() for _ in range(18))
    replacements = []
    for _ in range(25):
        start = pick(18)
        replacements.append(tuple(((start + j) % 18, pack()) for j in range(2 + pick(3))))

    def log(nkeys, nrows, nframes, changed):
        rows = tuple(bytes(pick(nkeys) for _ in range(12 + pick(31))) for _ in range(nrows))
        flags = [(pick(5), pick(6) == 0) for _ in range(nkeys)]
        initial = tuple(flags)
        batches = []
        for t in range(nframes):
            start = pick(nkeys)
            patch = []
            for j in range(changed + t % 2):
                key = (start + j) % nkeys
                flags[key] = ((pick(3), pick(3) == 0) if _enabled(flags[key])
                              else (3 + pick(2), False))
                patch.append((key, flags[key]))
            batches.append(tuple(patch))
        return "log", rows, initial, tuple(batches)

    return {
        "first": ("light", pixels, lamps, tuple(lighting)),
        "second": ("kit", kits, parts, tuple(replacements)),
        "third": log(8, 128, 48, 1),
        "adverse": log(96, 16, 5, 64),
    }
