"""Index the zoom tiles of rotated artwork scans for an image viewer."""


def label():
    return "Tile manifests for rotated artwork scans"


def make(seed, n, k):
    """Generate asset numbers and k distinct source image specifications."""
    if not n:
        return ()
    aspects = ((1, 1), (5, 4), (4, 3), (3, 2), (16, 9))
    specs = []
    for j in range(k):
        # An odd step visits all 8192 possible stored heights exactly once.
        height = 768 + (1937 * seed + 3137 * j) % 8192
        numerator, denominator = aspects[(seed + j) % len(aspects)]
        width = (height * numerator + denominator // 2) // denominator
        turn = (seed + 3 * j) % 4
        specs.append(b"R%d %dx%d" % (turn, width, height))

    first = (seed - 1) * 8192
    return tuple(b"%013d|" % (first + i) + specs[i % k] for i in range(n))


def prepare(item):
    """Strip the fixed-width asset number and separator."""
    return item[14:]


def finish(value):
    """List the oriented size and each level's grid and first tile index."""
    rotation, size = value.split(b" ")
    width, height = map(int, size.split(b"x"))
    if rotation in (b"R1", b"R3"):
        width, height = height, width
    parts = [b"%s %dx%d" % (rotation, width, height)]
    first = 0
    while True:
        cols = (width + 255) // 256
        rows = (height + 255) // 256
        parts.append(b"%dx%d@%d" % (cols, rows, first))
        if cols == rows == 1:
            return b" ".join(parts)
        first += cols * rows
        width = (width + 1) // 2
        height = (height + 1) // 2


def _levels(cols, rows):
    """A starting tile grid fixes the entire sequence of smaller grids."""
    parts = []
    first = 0
    while True:
        parts.append(b" %dx%d@%d" % (cols, rows, first))
        if cols == rows == 1:
            return b"".join(parts)
        first += cols * rows
        cols = (cols + 1) // 2
        rows = (rows + 1) // 2


def fast(items):
    manifests = {}
    levels = {}
    result = []
    for item in items:
        spec = item[14:]
        manifest = manifests.get(spec)
        if manifest is None:
            width, height = spec[3:].split(b"x")
            # ASCII digits preserve parity. Odd quarter turns swap the axes.
            if spec[1] & 1:
                width, height = height, width
                header = spec[:3] + width + b"x" + height
            else:
                header = spec
            grid = ((int(width) + 255) // 256, (int(height) + 255) // 256)
            suffix = levels.get(grid)
            if suffix is None:
                suffix = levels[grid] = _levels(*grid)
            manifest = manifests[spec] = header + suffix
        result.append(manifest)
    return tuple(result)
