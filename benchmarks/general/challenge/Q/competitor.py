"""Pack disjoint group totals into one integer and update them together."""
from itertools import repeat
from operator import itemgetter
from struct import Struct

try:
    from zlib import adler32
except ImportError:  # A minimal Python build can omit this extension.
    adler32 = None


def _totals(groups, table, binary=False):
    # With the initial low word set to zero, it accumulates the byte sum
    # modulo 65521. Bound each chunk so the ordinary sum cannot wrap.
    if adler32 is None:
        for group in groups:
            yield sum(group.translate(table))
        return
    limit = 65520 if binary else 65520 // (max(table) or 1)
    for group in groups:
        raw = group.translate(table)
        if len(raw) <= limit:
            yield adler32(raw, 0) & 65535
        else:
            total = 0
            for i in range(0, len(raw), limit):
                total += adler32(raw[i:i + limit], 0) & 65535
            yield total


def _codec(count, bits):
    """Return a little-endian slot size, integer encoder and byte decoder."""
    for stride, symbol in ((1, "B"), (2, "H"), (4, "I"), (8, "Q")):
        if bits <= 8 * stride:
            layout = Struct(f"<{count}{symbol}")

            def pack(items):
                return int.from_bytes(layout.pack(*items), "little")

            return stride, pack, layout.unpack

    # Large equal tile lengths can require more than 64 reciprocal bits.
    stride = (bits + 7) // 8

    def pack(items):
        return int.from_bytes(b"".join(x.to_bytes(stride, "little") for x in items), "little")

    def unpack(data):
        return tuple(int.from_bytes(data[i:i + stride], "little")
                     for i in range(0, len(data), stride))

    return stride, pack, unpack


def _plan(kind, sizes):
    count = len(sizes)
    longest = max(sizes, default=0)
    if kind == "image" and 0 in sizes:
        raise ZeroDivisionError("empty image tile")
    uniform = kind == "image" and count and sizes.count(longest) == count
    if uniform:
        # For the common denominator d, replace floor(x/d) by an exact
        # multiply and shift for every rounded numerator in this input.
        d = longest
        if d & (d - 1):
            shift = (d * (255 * d + d // 2)).bit_length()
            scale = ((1 << shift) + d - 1) // d
        else:
            shift = d.bit_length() - 1
            scale = 1
        bits = shift + 8
    elif kind == "image":
        bits = (255 * longest).bit_length()
    elif kind == "archive":
        bits = (255 * sum(sizes) + 23 * count).bit_length()
    elif kind == "services":
        bits = longest.bit_length()
    else:
        raise ValueError(kind)

    stride, pack, unpack = _codec(count, bits)
    length = stride * count
    if uniform or kind == "archive":
        mask = (1 << (length * 8)) - 1
        ones = mask // ((1 << (stride * 8)) - 1)

    if uniform and scale == 1:
        bias = (d // 2) * ones

        def render(word):
            return ((word + bias) >> shift).to_bytes(length, "little")[::stride]

    elif uniform:
        bias = (d // 2) * ones

        def render(word):
            scaled = ((word + bias) * scale) >> shift
            return scaled.to_bytes(length, "little")[::stride]

    elif kind == "image":
        def render(word):
            values = unpack(word.to_bytes(length, "little"))
            return bytes((x + n // 2) // n for x, n in zip(values, sizes))

    elif kind == "archive":
        bias = 23 * ones
        aligned = mask ^ (15 * ones)

        def render(word):
            padded = (word + bias) & aligned
            prefix = (padded * ones) & mask
            return (0,) + unpack(prefix.to_bytes(length, "little"))

    else:
        by_count = itemgetter(1)

        def render(word):
            values = unpack(word.to_bytes(length, "little"))
            return tuple(sorted(enumerate(values), key=by_count, reverse=True))

    return pack, render


def competitor(payload):
    """Apply ordered edits to a fixed byte grouping. Keep no state across jobs."""
    kind, groups, initial, edits = payload
    pack, render = _plan(kind, tuple(map(len, groups)))
    table = bytearray(initial)
    word = pack(_totals(groups, table, kind == "services"))
    previous = render(word)
    answers = [previous]
    columns = [None] * 256
    for code, value in edits:
        delta = value - table[code]
        if delta:
            table[code] = value
            column = columns[code]
            if column is None:
                column = pack(map(bytes.count, groups, repeat(code)))
                columns[code] = column
            if column:
                word += column * delta
                previous = render(word)
        answers.append(previous)
    return tuple(answers)
