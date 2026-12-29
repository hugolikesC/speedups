"""Resolve image sample points to the quadtree labels of their tiles."""

TILE = 256
SIDE = 4096


def label():
    return "Quadtree tile labels for image sample points"


def make(seed, n, k):
    """Sample different pixels while revisiting a set of image tiles."""
    phase, first = divmod(seed, SIDE * SIDE)
    points = []
    for i in range(n):
        cell = (first + (SIDE + 3) * (i % k)) % (SIDE * SIDE)
        offset = (phase + (TILE + 1) * i) % (TILE * TILE)
        row, col = divmod(cell, SIDE)
        dy, dx = divmod(offset, TILE)
        points.append(f"{col * TILE + dx:07d},{row * TILE + dy:07d}")
    return tuple(points)


def prepare(item):
    """Convert a zero-based pixel pair to a row-major tile number."""
    col = int(item[:7]) // TILE
    row = int(item[8:]) // TILE
    return row * SIDE + col


def finish(value):
    """Trace the twelve quadrants from the whole image down to one tile."""
    row, col = divmod(value, SIDE)
    path = []
    for bit in range(11, -1, -1):
        quadrant = 2 * ((row >> bit) & 1) + ((col >> bit) & 1)
        path.append("0123"[quadrant])
    return "".join(path)


def _double(grid):
    """Concatenate every high and low path, keeping row and column order."""
    return [[a + b for a in high for b in low]
            for high in grid for low in grid]


def fast(items):
    labels = {}
    fragments = None
    output = []
    for item in items:
        col = int(item[:7]) // TILE
        row = int(item[8:]) // TILE
        cell = row * SIDE + col
        path = labels.get(cell)
        if path is None:
            if not labels:
                # A batch confined to one tile needs no fragment table.
                path = finish(cell)
            else:
                if fragments is None:
                    fragments = _double(_double(("01", "23")))
                path = (fragments[row >> 8][col >> 8]
                        + fragments[(row >> 4) & 15][(col >> 4) & 15]
                        + fragments[row & 15][col & 15])
            labels[cell] = path
        output.append(path)
    return tuple(output)
