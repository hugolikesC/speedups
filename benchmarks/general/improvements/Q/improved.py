"""Demand-driven byte filtering with group totals in output-ready lanes."""

from itertools import repeat
from operator import itemgetter, mul
from struct import Struct

try:
    from zlib import adler32
except ImportError:
    adler32 = None


def _sums(groups, table, binary):
    """The low word of adler32(raw, 0) sums raw modulo 65521."""
    if adler32 is None:
        for g in groups:
            yield g.translate(table).count(1) if binary else sum(g.translate(table))
        return
    limit = 65520 if binary else 65520 // (max(table) or 1)
    low = high = None
    for g in groups:
        n = len(g)
        if n <= limit:
            yield adler32(g.translate(table), 0) & 65535
        elif limit >= 65520 // 30 or n <= 3 * limit:
            raw = g.translate(table)
            yield sum(adler32(raw[i:i + limit], 0) & 65535
                      for i in range(0, n, limit))
        else:
            # Each half-byte table can sum 4368 raw entries without wrapping.
            if low is None:
                packed = int.from_bytes(table, "little")
                mask = int.from_bytes(b"\x0f" * 256, "little")
                low = (packed & mask).to_bytes(256, "little")
                high = ((packed >> 4) & mask).to_bytes(256, "little")
            total = 0
            span = 65520 // 15
            for i in range(0, n, span):
                block = g[i:i + span]
                total += adler32(block.translate(low), 0) & 65535
                total += (adler32(block.translate(high), 0) & 65535) << 4
            yield total


def _codec(n, bits):
    for width, fmt in ((1, "B"), (2, "H"), (4, "I"), (8, "Q")):
        if bits <= 8 * width:
            fields = Struct(f"<{n}{fmt}")

            def encode(items):
                return int.from_bytes(fields.pack(*items), "little")

            return width, encode, fields.unpack

    width = (bits + 7) // 8

    def encode(items):
        raw = b"".join(item.to_bytes(width, "little") for item in items)
        return int.from_bytes(raw, "little")

    def decode(raw):
        return tuple(int.from_bytes(raw[i:i + width], "little")
                     for i in range(0, len(raw), width))

    return width, encode, decode


def _precision(d):
    # Exact division by powers of two. For other divisors ensure the
    # approximation error is strictly less than one unit of remainder.
    if (d & (d - 1)) == 0:
        return d.bit_length() - 1
    return (d * (255 * d + d // 2)).bit_length()


def _image(sizes):
    n = len(sizes)
    d = sizes[0]
    uniform = sizes.count(d) == n
    bits = _precision(d) if uniform else max(map(_precision, sizes))
    width, encode, _ = _codec(n, 8 + bits)
    unit = 1 << (8 * (width - 1))
    if uniform:
        factor = 1 + (unit - 1) // d

        def column(items):
            return encode(items) * factor

        bias = column(repeat(d // 2, n))
    else:
        factors = tuple(1 + (unit - 1) // size for size in sizes)

        def column(items):
            return encode(map(mul, items, factors))

        bias = column(size // 2 for size in sizes)

    length = n * width

    def render(word):
        return word.to_bytes(length, "little")[width - 1::width]

    return column, bias, render


def _archive(sizes):
    n = len(sizes)
    width, encode, decode = _codec(n, (255 * sum(sizes) + 23 * n).bit_length())
    length = n * width
    mask = (1 << (8 * length)) - 1
    ones = int.from_bytes((b"\x01" + bytes(width - 1)) * n, "little")
    aligned = mask ^ (15 * ones)
    lane = 8 * width
    previous = reply = None

    def render(word):
        nonlocal previous, reply
        prefix = word & aligned
        if prefix == previous:
            return reply
        previous = prefix
        if n <= 64:
            prefix = (prefix * ones) & mask
        else:
            # Doubling keeps very long prefix computations near linear.
            shift = lane
            while shift < length * 8:
                prefix = (prefix + (prefix << shift)) & mask
                shift *= 2
        reply = (0,) + decode(prefix.to_bytes(length, "little"))
        return reply

    return encode, 23 * ones, render


def _services(sizes):
    n = len(sizes)
    width, encode, decode = _codec(n, max(sizes).bit_length())
    length = n * width
    key = itemgetter(1)

    def render(word):
        counts = decode(word.to_bytes(length, "little"))
        return tuple(sorted(enumerate(counts), key=key, reverse=True))

    return encode, 0, render


def _filter(groups, start, end, lo, hi):
    """Restrict groups in [start, end) to the subalphabet [lo, hi)."""
    drop = bytes(range(start, lo)) + bytes(range(hi, end))
    return tuple(g.translate(None, drop) for g in groups)


def _finder(groups, sizes, column):
    # Do not filter when an average row is shorter than the byte alphabet.
    cutoff = 256 * len(groups)
    allow = sum(sizes) >= cutoff
    bands = [None] * 8
    uses = [0] * 8
    leaves = [None] * 32
    misses = 0

    def discover(code):
        nonlocal misses
        misses += 1
        rows = groups
        if allow and misses > 8:
            band = code >> 5
            first = band << 5
            rows = bands[band]
            if rows is None:
                rows = bands[band] = _filter(groups, 0, 256, first, first + 32)
            uses[band] += 1
            if uses[band] == 5 and sum(map(len, rows)) < cutoff:
                # Keep using the small parent for all remaining codes.
                base = band * 4
                leaves[base:base + 4] = [rows] * 4
            if uses[band] > 4:
                leaf = code >> 3
                if leaves[leaf] is None:
                    lo = leaf << 3
                    leaves[leaf] = _filter(rows, first, first + 32, lo, lo + 8)
                rows = leaves[leaf]
        return column(map(bytes.count, rows, repeat(code)))

    return discover


def improved(payload):
    """Keep calibrated totals and answer each edit without looking ahead."""
    kind, groups, initial, edits = payload
    if not groups:
        blank = b"" if kind == "image" else (0,) if kind == "archive" else ()
        return (blank,) + tuple(blank for _ in edits)
    sizes = tuple(map(len, groups))
    if kind == "image":
        column, bias, render = _image(sizes)
    elif kind == "archive":
        column, bias, render = _archive(sizes)
    elif kind == "services":
        column, bias, render = _services(sizes)
    else:
        raise ValueError(kind)

    table = bytearray(initial)
    cache = [None] * 256
    # A constant with at most one exception needs no dense translation.
    base = table[0] if table[0] in (table[1], table[2]) else table[1]
    common = table.count(base)
    if common >= 255:
        word = bias + (column(sizes) * base if base else 0)
        if common == 255:
            code = next(i for i, value in enumerate(table) if value != base)
            effect = column(map(bytes.count, groups, repeat(code)))
            cache[code] = effect
            word += effect * (table[code] - base)
    else:
        word = bias + column(_sums(groups, initial, kind == "services"))
    reply = render(word)
    history = [reply]
    discover = _finder(groups, sizes, column)
    for code, value in edits:
        delta = value - table[code]
        if delta:
            table[code] = value
            effect = cache[code]
            if effect is None:
                effect = cache[code] = discover(code)
            if effect:
                if delta == 1:
                    word += effect
                elif delta == -1:
                    word -= effect
                else:
                    word += effect * delta
                reply = render(word)
        history.append(reply)
    return tuple(history)
