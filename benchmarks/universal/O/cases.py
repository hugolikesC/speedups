"""Three exact batch operations on planar geometry and binary survey tiles."""

from math import gcd


def _draws(seed):
    """Local Park–Miller generator, scaled with integers for reproducible lists."""
    state = 1 + seed % 2_147_483_646

    def draw(limit):
        nonlocal state
        state = state * 16_807 % 2_147_483_647
        return (state - 1) * limit // 2_147_483_646

    return draw


def _parts(seed):
    draw = _draws(seed)
    catalog = []
    for i in range(8):
        # Two points at the same height and one below ensure positive area.
        points = [(0, 70 + i), (20, 70 + i), (10, -60)]
        for x in range(30, 180, 10):
            y = 35 + draw(64)
            points.append((x, y if x % 20 else -y))
        catalog.append(points)
    jobs = list(range(8)) + [draw(8) for _ in range(88)]
    return [tuple((x, y) for x, y in catalog[j]) for j in jobs]


def _chain(points):
    side = []
    for x, y in points:
        while len(side) >= 2:
            u, v = side[-2]
            s, t = side[-1]
            if (s - u) * (y - v) > (t - v) * (x - u):
                break
            side.pop()
        side.append((x, y))
    return side[:-1]


def _stock_area(points):
    """Minimum rectangular stock area as a reduced rational number."""
    ordered = sorted(points)
    hull = _chain(ordered) + _chain(reversed(ordered))
    # Project onto each hull edge and its perpendicular. The two spans
    # each carry a factor of the edge length, removed by dividing by norm.
    best, scale = None, 1
    x0, y0 = hull[-1]
    for x1, y1 in hull:
        dx, dy = x1 - x0, y1 - y0
        along = [dx*x + dy*y for x, y in hull]
        across = [dx*y - dy*x for x, y in hull]
        area = (max(along) - min(along)) * (max(across) - min(across))
        norm = dx*dx + dy*dy
        if best is None or area * scale < best * norm:
            best, scale = area, norm
        x0, y0 = x1, y1
    factor = gcd(best, scale)
    return best // factor, scale // factor


def _tiles(seed):
    draw = _draws(seed)
    tiles = []
    # Four survey sectors contain different proportions of uniform tiles,
    # straight banks and irregular shorelines with isolated gaps or islands.
    for regular in (2, 5, 7, 3):
        for _ in range(512):
            kind = draw(8)
            if kind < regular:
                width = 0 if kind == 0 else 16 if kind == 1 else 1 + draw(15)
                bits = ((1 << width) - 1).to_bytes(2, "little") * 16
            else:
                width = 3 + draw(11)
                mask = 0
                for y in range(16):
                    width = min(15, max(1, width + draw(5) - 2))
                    line = (1 << width) - 1
                    if draw(4) == 0:
                        line ^= 1 << draw(16)
                    mask |= line << (16 * y)
                bits = mask.to_bytes(32, "little")
            tiles.append((len(tiles), bits))
    return tiles


def _mask(tile):
    return tile[1]


# A bit in the last column has no right neighbour, even if the next row starts full.
_HAS_RIGHT = int.from_bytes(b"\xff\x7f" * 16, "little")


def _land(tile):
    """Land pixels, exposed unit sides and Euler characteristic, or no land."""
    mask = int.from_bytes(tile[1], "little")
    if not mask:
        return None
    horizontal = mask & (mask >> 1) & _HAS_RIGHT
    vertical = mask & (mask >> 16)
    pixels = mask.bit_count()
    edges = horizontal.bit_count() + vertical.bit_count()
    faces = (horizontal & (horizontal >> 16)).bit_count()
    return pixels, 4 * pixels - 2 * edges, pixels - edges + faces


def _boxes(seed):
    draw = _draws(seed)
    boxes = []
    for _ in range(4096):
        width, height = 8 + draw(121), 8 + draw(121)
        left, top = draw(8193 - width), draw(8193 - height)
        boxes.append([left, top, left + width, top + height])
    return boxes


def _bounds(box):
    return tuple(box)


def _pixel_area(box):
    left, top, right, bottom = box
    return (right - left) * (bottom - top)


def cases(seed):
    """Yield (name, operation, fresh list factory, optional key) for an integer seed."""
    yield "o-stock", _stock_area, lambda: _parts(seed), None
    yield "o-shore", _land, lambda: _tiles(seed), _mask
    yield "o-boxes", _pixel_area, lambda: _boxes(seed), _bounds
