"""Fresh numerical batches. Factories retain only immutable source data."""
from math import comb
from random import Random


def _contrast(tile):
    total = sum(tile)
    return len(tile) * sum(v * v for v in tile) - total * total


def _tiles(rng):
    # A 4 by 4 grayscale atlas with two solid fills and 30 textures.
    atlas = [(0,) * 16, (255,) * 16]
    for level in range(1, 31):
        base = level * 8
        atlas.append((base,) + tuple(base + rng.randint(-7, 7) for _ in range(15)))
    tiles = atlas + [rng.choice(atlas) for _ in range(2016)]
    rng.shuffle(tiles)
    pixels = tuple(tiles)

    def make_items():
        return [bytes(tile) for tile in pixels]

    return make_items


def _spread(x):
    # Place a 16-bit coordinate in the even positions of a 32-bit integer.
    x = (x | (x << 8)) & 0x00FF00FF
    x = (x | (x << 4)) & 0x0F0F0F0F
    x = (x | (x << 2)) & 0x33333333
    return (x | (x << 1)) & 0x55555555


def _morton(text):
    pair = int(text, 16)
    return _spread(pair >> 16) | (_spread(pair & 65535) << 1)


def _coordinates(rng):
    # A rectangular scan, serialized as four hex digits per coordinate.
    left = rng.randint(0, 65536 - 64)
    top = rng.randint(0, 65536 - 32)

    def make_items():
        return [f"{x:04x}{y:04x}" for y in range(top, top + 32)
                for x in range(left, left + 64)]

    return make_items


def _excursion(samples):
    # Largest upward accumulation over a contiguous interval, allowing empty.
    best = running = 0
    for value in samples:
        running += value
        if running < 0:
            running = 0
        elif running > best:
            best = running
    return best


def _windows(rng):
    # A quantized residual stream goes from idle to active and back to idle.
    idle = tuple(tuple(rng.randint(-2, 2) for _ in range(16)) for _ in range(8))
    start = tuple(rng.choice(idle) for _ in range(600))
    active = tuple(tuple(rng.randint(-60, 60) for _ in range(16)) for _ in range(900))
    end = tuple(rng.choice(idle) for _ in range(300))
    readings = start + active + end

    def make_items():
        return [list(window) for window in readings]

    return make_items


def _paths(points):
    x0, y0, x1, y1 = points
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    return comb(dx + dy, dx)


def _shape(points):
    x0, y0, x1, y1 = points
    a, b = abs(x1 - x0), abs(y1 - y0)
    return (a, b) if a <= b else (b, a)


def _routes(rng):
    # The eight reflections and axis swaps of each displacement share a count.
    points = []
    for i in range(12):
        a, b = 56 + i, rng.randint(80, 125)
        for dx, dy in ((a, b), (b, a)):
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                x, y = rng.randint(128, 896), rng.randint(128, 896)
                points.append((x, y, x + sx * dx, y + sy * dy))
    rng.shuffle(points)
    coordinates = tuple(points)

    def make_items():
        return [(x, y, u, v) for x, y, u, v in coordinates]

    return make_items


def cases(seed):
    """Yield (name, pure function, fresh list factory, optional projection)."""
    rng = Random(seed)
    yield "h-contrast", _contrast, _tiles(rng), None
    yield "h-morton", _morton, _coordinates(rng), None
    yield "h-excursion", _excursion, _windows(rng), tuple
    yield "h-paths", _paths, _routes(rng), _shape
