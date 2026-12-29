"""Display coordinates and physical sort keys for a 128 by 128 LED panel."""


def label():
    return "LED wiring sort keys for display observations"


def make(seed, n, k):
    if not n:
        return ()
    # Each visit gets a new sequence number and revisits a cycle of k pixels.
    return tuple(((seed + i) << 14) | ((seed + 129 * (i % k)) & 0x3FFF)
                 for i in range(n))


def prepare(item):
    """Extract the column,row label shown by the panel inspector."""
    row, column = divmod(item & 0x3FFF, 128)
    return f"{column},{row}"


def finish(value):
    """Return the zero-based position along the continuous LED strip."""
    column, row = value.split(",")
    x, y = int(column), int(row)
    return 128 * y + (127 - x if y % 2 else x)


def fast(items):
    # Bit 7 is the low bit of the row. On odd rows flip all seven column bits.
    keys = [(item & 0x3FFF) ^ 0x7F if item & 0x80 else item & 0x3FFF
            for item in items]
    return tuple(keys)
