"""Label the image section containing each marked pixel of a large drawing."""


def label():
    return "Drawing section labels from pixel addresses"


def make(seed, n, k):
    """Generate Morton addresses with distinct pixel offsets inside sections."""
    if not n:
        return ()
    start = 137 * seed + (seed >> 16)
    points = []
    for i in range(n):
        section = (start + 27947 * (i % k)) & 0xFFFF
        offset = (seed + 3613 * i) & 0xFFFF
        points.append((section << 16) | offset)
    return tuple(points)


def prepare(item):
    """Return the section's binary path in the drawing index."""
    return f"{item >> 16:016b}"


def _column(x):
    high, low = divmod(x, 26)
    name = (chr(64 + high) if high else "") + chr(65 + low)
    first = x * 256
    return f"Column {name} (x {first}-{first + 255})"


def _row(y):
    first = y * 256
    return f", row {y + 1} (y {first}-{first + 255})"


def finish(value):
    """The index alternates horizontal and vertical decisions, x first."""
    return _column(int(value[::2], 2)) + _row(int(value[1::2], 2))


def _compact(bits):
    """Gather eight bits from the even positions of a 16-bit word."""
    pairs = (bits | (bits >> 1)) & 0x3333
    halves = (pairs | (pairs >> 2)) & 0x0F0F
    return (halves | (halves >> 4)) & 0xFF


def fast(items):
    """Share column and row descriptions even between different sections."""
    labels = {}
    columns = {}
    rows = {}
    output = []
    for item in items:
        section = item >> 16
        text = labels.get(section)
        if text is None:
            # Keep bits spread out for lookup. Compact only a new coordinate.
            xb = section & 0xAAAA
            yb = section & 0x5555
            if xb not in columns:
                columns[xb] = _column(_compact(xb >> 1))
            if yb not in rows:
                rows[yb] = _row(_compact(yb))
            text = columns[xb] + rows[yb]
            labels[section] = text
        output.append(text)
    return tuple(output)
