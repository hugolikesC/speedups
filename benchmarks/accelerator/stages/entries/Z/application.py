"""Select SVG preview windows for detail markers on a tiled drawing."""

_DEPTH = 24


def label():
    return "SVG preview windows for sections of a tiled drawing"


def _address(cell):
    return "".join("0123"[(cell >> bit) & 3]
                   for bit in range(2 * _DEPTH - 2, -1, -2))


def make(seed, n, k):
    rows = []
    for i in range(n):
        group = i % k
        level = 8 + (seed + 3 * group) % 10
        # Odd strides keep section numbers and local cells distinct within
        # their respective power-of-four ranges.
        section = (seed + 10_000_003 * group) % (4 ** level)
        cells = 4 ** (_DEPTH - level)
        local = ((seed - 1) // 65536 + 1_000_003 * i) % cells
        address = _address(section * cells + local)
        rows.append(f"{address}@{level:02d}")
    return tuple(rows)


def prepare(item):
    """The tile store uses the requested prefix of the marker's address."""
    return item[:int(item[-2:])].encode("ascii")


def finish(value):
    """Descend the quadtree in drawing coordinates, with y increasing down."""
    left = top = 0
    side = 1 << _DEPTH
    for digit in value:
        side >>= 1
        # The two low bits of each ASCII digit encode east and south.
        if digit & 1:
            left += side
        if digit & 2:
            top += side
    return f"{left} {top} {side} {side}"


def fast(items):
    """Split a whole path into column and row bits in two translations."""
    if not items:
        return ()
    column_bits = bytes.maketrans(b"0123", b"0101")
    row_bits = bytes.maketrans(b"0123", b"0011")
    levels = {}
    views = {}
    results = []
    for item in items:
        tag = item[-2:]
        zoom = levels.get(tag)
        if zoom is None:
            level = int(tag)
            side = 1 << (_DEPTH - level)
            zoom = levels[tag] = (level, side, f"{side} {side}")
        level, side, extent = zoom
        section = item[:level]
        view = views.get(section)
        if view is None:
            path = section.encode("ascii")
            left = int(path.translate(column_bits), 2) * side
            top = int(path.translate(row_bits), 2) * side
            view = views[section] = f"{left} {top} {extent}"
        results.append(view)
    return tuple(results)
